"""Tools that let the model manage the tasks.

The model reads the docstring of each tool and the description of its fields.
"""

import datetime as dt
import inspect
import json
import re
from abc import abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Annotated, Any, ClassVar

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    ValidationError,
    WithJsonSchema,
)

from application.model import ToolCall, ToolDefinition, ToolResult
from application.storage import StorageUnavailableError
from application.tasks import TaskNotFoundError, Tasks
from domain.task import InvalidTaskError, Task, TaskStatus

TIME_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"
WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)


def _parse_time(value: object) -> dt.time:
    if not isinstance(value, str) or not re.fullmatch(TIME_PATTERN, value):
        raise ValueError("must be HH:MM, from 00:00 to 23:59")
    return dt.time.fromisoformat(value)


HourAndMinute = Annotated[
    dt.time,
    BeforeValidator(_parse_time),
    WithJsonSchema({"type": "string", "pattern": TIME_PATTERN}),
]


def _describe(task: Task) -> dict[str, Any]:
    day = None if task.whole_week else task.date
    return {
        "id": task.id,
        "title": task.title,
        "date": day.isoformat() if day else None,
        "weekday": WEEKDAYS[day.weekday()] if day else None,
        "any_day_from": None if day else task.date.isoformat(),
        "any_day_until": None if day else task.last_day.isoformat(),
        "time": task.time.strftime("%H:%M") if task.time else None,
        "duration_minutes": task.duration_minutes,
        "status": task.status.value,
    }


class UnseenTasksError(Exception):
    """The model must compare the new task with the ones of that day first."""

    def __init__(self, tasks: list[Task]) -> None:
        super().__init__(
            "There are already these pending tasks for that day or week: "
            f"{_to_json([_describe(task) for task in tasks])}. "
            "Compare what they mean, not only their words. If the new one is the "
            "same thing, do not create it: move the existing one if the user gives "
            "a new day or time, or say that it already existed. If it is a different "
            "thing, call create_task again. Words like also or another mean that "
            "the user wants one more: call create_task again without asking. "
            "Otherwise, if in doubt, ask the user"
        )


class DeletionNotConfirmedError(Exception):
    """The user must confirm the deletion in the next message."""

    def __init__(self, task: Task) -> None:
        super().__init__(
            f"The user has not confirmed yet that this task must be deleted: "
            f"{_to_json(_describe(task))}. Do not call delete_task again now: name the "
            "task in your reply and ask the user to confirm that it must be deleted"
        )


@dataclass
class ToolContext:
    """What the tools can use while one message is answered.

    `confirmable` has the tasks that the previous reply asked to delete, and
    `deletion_requests` the ones that need a confirmation in the next message.
    """

    tasks: Tasks
    confirmable: frozenset[str] = frozenset()
    deletion_requests: list[str] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)
    just_shown: set[str] = field(default_factory=set)


class TaskTool(BaseModel):
    """Base of the tools: the fields are the arguments that the model sends."""

    model_config = ConfigDict(extra="forbid")

    name: ClassVar[str]
    changes_data: ClassVar[bool]

    @abstractmethod
    def run(self, context: ToolContext) -> dict[str, Any]:
        """Do the work and return what the model needs to know."""


class CreateTask(TaskTool):
    """Save a new task. Use it only when the user asks for it or dictates it.

    If the user does not say the day, send a null date: the task is saved for any day
    of this week. Do not guess the day.
    """

    name = "create_task"
    changes_data = True

    title: str = Field(
        description="Short title in the language of the user, up to 200 characters"
    )
    date: dt.date | None = Field(
        description="Day of the task, or any day of its week if whole_week is true. "
        "Null if the user did not say it, even if today or tomorrow seems likely"
    )
    time: HourAndMinute | None = Field(
        description="Start time as HH:MM, 24 hours. Null if the user did not say it"
    )
    duration_minutes: int | None = Field(
        description="From 1 to 1440. Null if the user did not say it"
    )
    whole_week: bool = Field(
        description="True if the user says a week, such as next week, and not a day"
    )

    def run(self, context: ToolContext) -> dict[str, Any]:
        task = context.tasks.draft(
            self.title, self.date, self.time, self.duration_minutes, self.whole_week
        )
        unseen = [
            other
            for other in context.tasks.agenda(task.date, task.last_day)
            if other.status is TaskStatus.PENDING and other.id not in context.seen
        ]
        if unseen:
            context.just_shown.update(other.id for other in unseen)
            raise UnseenTasksError(unseen)
        context.tasks.add(task)
        context.seen.add(task.id)
        return _describe(task)


class ViewAgenda(TaskTool):
    """Read the pending and done tasks of some days, up to 31 at a time.

    It includes the tasks for any day of the weeks of those days. Use it also to find
    the id of a task before moving or completing it.
    """

    name = "view_agenda"
    changes_data = False

    start: dt.date = Field(description="First day")
    end: dt.date = Field(description="Last day, included")

    def run(self, context: ToolContext) -> dict[str, Any]:
        found = context.tasks.agenda(self.start, self.end)
        context.just_shown.update(task.id for task in found)
        return {"tasks": [_describe(task) for task in found]}


class MoveTask(TaskTool):
    """Change the day or the time of a pending task.

    Use it only when the user asks for it. If several tasks match, ask which one.
    """

    name = "move_task"
    changes_data = True

    task_id: str = Field(description="Id returned by view_agenda or create_task")
    date: dt.date | None = Field(description="New day. Null to keep the current one")
    time: HourAndMinute | None = Field(
        description="New start time as HH:MM, 24 hours. Null to keep the current one"
    )
    whole_week: bool = Field(
        description="True only to leave the task for any day of the week of the date"
    )

    def run(self, context: ToolContext) -> dict[str, Any]:
        return _describe(
            context.tasks.move(self.task_id, self.date, self.time, self.whole_week)
        )


class CompleteTask(TaskTool):
    """Mark a task as done.

    Use it only when the user says that it is done. If several tasks match, ask
    which one.
    """

    name = "complete_task"
    changes_data = True

    task_id: str = Field(description="Id returned by view_agenda or create_task")

    def run(self, context: ToolContext) -> dict[str, Any]:
        return _describe(context.tasks.complete(self.task_id))


class DeleteTask(TaskTool):
    """Delete a task permanently. A task that is done is completed, not deleted.

    Use it only when the user asks to delete, remove or cancel a task. The first call
    deletes nothing: it returns an error, and you must ask the user to confirm. Call it
    again only if the next message of the user confirms it. If several tasks match, ask
    which one.
    """

    name = "delete_task"
    changes_data = True

    task_id: str = Field(
        description="Id returned by another tool, or listed as waiting for confirmation"
    )

    def run(self, context: ToolContext) -> dict[str, Any]:
        if self.task_id not in context.confirmable:
            task = context.tasks.find(self.task_id)
            if task.id not in context.deletion_requests:
                context.deletion_requests.append(task.id)
            raise DeletionNotConfirmedError(task)
        return {"deleted": _describe(context.tasks.delete(self.task_id))}


TOOLS: dict[str, type[TaskTool]] = {
    tool.name: tool
    for tool in (CreateTask, ViewAgenda, MoveTask, CompleteTask, DeleteTask)
}


class ToolSession:
    """Run the calls that the model asks for while one message is answered."""

    def __init__(self, tasks: Tasks, confirmable: Iterable[str] = ()) -> None:
        self._context = ToolContext(tasks, frozenset(confirmable))
        self.storage_failed_while_changing = False

    @property
    def deletion_requests(self) -> tuple[str, ...]:
        """Return the tasks that the user must confirm in the next message."""
        return tuple(self._context.deletion_requests)

    def describe_confirmable(self) -> str:
        """Write the tasks that this message can confirm, or nothing."""
        waiting = []
        for task_id in sorted(self._context.confirmable):
            try:
                waiting.append(_describe(self._context.tasks.find(task_id)))
            except TaskNotFoundError:
                continue
        if not waiting:
            return ""
        return (
            "Your previous reply asked the user to confirm the deletion of these "
            f"tasks: {_to_json(waiting)}. If the new message confirms it, call "
            "delete_task with their id. If not, do not delete them.\n"
        )

    def results_sent(self) -> None:
        """Remember that the model has received the results of its last calls."""
        self._context.seen |= self._context.just_shown

    def run(self, call: ToolCall) -> ToolResult:
        """Run a call. What the model can correct becomes an error result."""
        tool = TOOLS.get(call.name)
        if tool is None:
            return _error(call, "This tool does not exist")
        try:
            content = tool.model_validate(call.arguments).run(self._context)
        except ValidationError as error:
            return _error(call, _explain(error))
        except (
            InvalidTaskError,
            TaskNotFoundError,
            UnseenTasksError,
            DeletionNotConfirmedError,
        ) as error:
            return _error(call, str(error))
        except StorageUnavailableError:
            self.storage_failed_while_changing = tool.changes_data
            raise
        return ToolResult(
            call_id=call.id,
            content=_to_json(content),
            data_changed=tool.changes_data,
        )


class TaskTools:
    """Describe the tools to the model and start a session for each message."""

    def __init__(self, tasks: Tasks) -> None:
        self._tasks = tasks
        self.definitions = [_define(tool) for tool in TOOLS.values()]

    def start(self, confirmable: Iterable[str] = ()) -> ToolSession:
        """Create a session in which the model has not seen any task yet.

        Only the tasks in `confirmable` can be deleted.
        """
        return ToolSession(self._tasks, confirmable)


def _to_json(content: object) -> str:
    return json.dumps(content, ensure_ascii=False)


def _define(tool: type[TaskTool]) -> ToolDefinition:
    schema = tool.model_json_schema()
    schema.pop("description", None)
    return ToolDefinition(tool.name, inspect.getdoc(tool) or "", schema)


def _error(call: ToolCall, reason: str) -> ToolResult:
    return ToolResult(call.id, f"Nothing was changed. {reason}", is_error=True)


def _explain(error: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(map(str, detail['loc'])) or 'arguments'}: {detail['msg']}"
        for detail in error.errors()
    )
