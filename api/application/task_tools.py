"""Tools that let the model manage the tasks."""

import datetime as dt
from typing import Any

from pydantic import Field

from application.tool_base import (
    HourAndMinute,
    Tool,
    ToolContext,
    describe_task,
    to_json,
)
from domain.task import Task, TaskStatus


class UnseenTasksError(Exception):
    """The model must compare the new task with the ones of that day first."""

    def __init__(self, tasks: list[Task]) -> None:
        super().__init__(
            "There are already these pending tasks for that day or week: "
            f"{to_json([describe_task(task) for task in tasks])}. "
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
            f"{to_json(describe_task(task))}. Do not call delete_task again now: name "
            "the task in your reply and ask the user to confirm that it must be deleted"
        )


class CreateTask(Tool):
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
        return describe_task(task)


class ViewAgenda(Tool):
    """Read the pending, done and skipped tasks of some days, up to 31 at a time.

    It includes the tasks for any day of the weeks of those days. Use it also to find
    the id of a task before changing it.
    """

    name = "view_agenda"
    changes_data = False

    start: dt.date = Field(description="First day")
    end: dt.date = Field(description="Last day, included")

    def run(self, context: ToolContext) -> dict[str, Any]:
        found = context.tasks.agenda(self.start, self.end)
        context.just_shown.update(task.id for task in found)
        return {"tasks": [describe_task(task) for task in found]}


class ViewOverdue(Tool):
    """Read the overdue tasks: the pending ones whose day or week has passed.

    It returns all of them, from the oldest to the newest, without a limit of days.
    """

    name = "view_overdue"
    changes_data = False

    def run(self, context: ToolContext) -> dict[str, Any]:
        found = context.tasks.overdue()
        context.just_shown.update(task.id for task in found)
        return {"tasks": [describe_task(task) for task in found]}


class MoveTask(Tool):
    """Change the day or the time of a pending task.

    Use it only when the user asks for it. If several tasks match, ask which one.
    """

    name = "move_task"
    changes_data = True

    task_id: str = Field(description="Id returned by another tool")
    date: dt.date | None = Field(description="New day. Null to keep the current one")
    time: HourAndMinute | None = Field(
        description="New start time as HH:MM, 24 hours. Null to keep the current one"
    )
    whole_week: bool = Field(
        description="True only to leave the task for any day of the week of the date"
    )

    def run(self, context: ToolContext) -> dict[str, Any]:
        return describe_task(
            context.tasks.move(self.task_id, self.date, self.time, self.whole_week)
        )


class CompleteTask(Tool):
    """Mark a task as done.

    Use it only when the user says that it is done. If several tasks match, ask
    which one.
    """

    name = "complete_task"
    changes_data = True

    task_id: str = Field(description="Id returned by another tool")

    def run(self, context: ToolContext) -> dict[str, Any]:
        return describe_task(context.tasks.complete(self.task_id))


class SkipTask(Tool):
    """Mark a task as skipped: it was not done and will not be, but it is kept.

    Use it only when the user says that they are not going to do it. If they ask to
    delete it, use delete_task. If several tasks match, ask which one.
    """

    name = "skip_task"
    changes_data = True

    task_id: str = Field(description="Id returned by another tool")

    def run(self, context: ToolContext) -> dict[str, Any]:
        return describe_task(context.tasks.skip(self.task_id))


class DeleteTask(Tool):
    """Delete a task, which cannot be restored. If it is done, complete it instead.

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
        return {"deleted": describe_task(context.tasks.delete(self.task_id))}
