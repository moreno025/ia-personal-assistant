"""List of the tools of the assistant, and the session that runs them."""

import inspect
from collections.abc import Iterable

from pydantic import ValidationError

from application.day_plan import DayPlanner, InvalidPlanError
from application.memories import Memories, MemoryNotFoundError
from application.memory_text import NumberedMemories, describe_memory
from application.memory_tools import (
    DeleteMemory,
    ForgettingNotConfirmedError,
    PermissionToRememberError,
    SaveMemory,
    UnseenMemoriesError,
    ViewMemories,
)
from application.model import ToolCall, ToolDefinition, ToolResult
from application.plan_tools import (
    PlanDay,
    PlanNotConfirmedError,
    SavePlan,
    describe_plan,
)
from application.review_tools import SaveReviewReasons
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.settings_tools import ChangeSettings
from application.task_tools import (
    CompleteTask,
    CreateTask,
    DeleteTask,
    DeletionNotConfirmedError,
    MoveTask,
    SkipTask,
    UnseenTasksError,
    ViewAgenda,
    ViewOverdue,
)
from application.tasks import TaskNotFoundError, Tasks
from application.tool_base import Tool, ToolContext, describe_task, to_json
from domain.day_plan import DayPlan
from domain.memory import InvalidMemoryError
from domain.review import InvalidReasonError
from domain.settings import InvalidSettingsError
from domain.task import InvalidTaskError

TOOLS: dict[str, type[Tool]] = {
    tool.name: tool
    for tool in (
        CreateTask,
        ViewAgenda,
        ViewOverdue,
        MoveTask,
        CompleteTask,
        SkipTask,
        DeleteTask,
        PlanDay,
        SavePlan,
        ChangeSettings,
        SaveReviewReasons,
        ViewMemories,
        SaveMemory,
        DeleteMemory,
    )
}


class ToolSession:
    """Run the calls that the model asks for while one message is answered."""

    def __init__(self, context: ToolContext) -> None:
        self._context = context
        self.failed_while_changing = False

    @property
    def deletion_requests(self) -> tuple[str, ...]:
        """Return the tasks and memories whose deletion waits for the next message."""
        return tuple(self._context.deletion_requests)

    @property
    def proposed_plan(self) -> DayPlan | None:
        """Return the plan that the user can confirm in the next message."""
        return self._context.proposed_plan

    @property
    def asks_to_remember(self) -> bool:
        """Tell whether the next message can allow remembering something delicate."""
        return self._context.asks_to_remember

    def count_memories(self) -> str:
        """Write how much is remembered of the user, or nothing."""
        return self._context.remembered.count()

    def describe_confirmable(self) -> str:
        """Write what this message can confirm, if there is anything."""
        return (
            self._describe_deletions()
            + self._describe_forgetting()
            + self._describe_permission()
            + self._describe_pending_plan()
        )

    def _describe_deletions(self) -> str:
        waiting = []
        for task_id in sorted(self._context.confirmable):
            if self._context.remembered.number_of(task_id):
                continue
            try:
                waiting.append(describe_task(self._context.tasks.find(task_id)))
            except TaskNotFoundError:
                continue
        if not waiting:
            return ""
        return (
            "Your previous reply asked the user to confirm the deletion of these "
            f"tasks: {to_json(waiting)}. If the new message confirms it, call "
            "delete_task with their id. If not, do not delete them.\n"
        )

    def _describe_forgetting(self) -> str:
        remembered = self._context.remembered
        numbers = sorted(
            number
            for memory_id in self._context.confirmable
            if (number := remembered.number_of(memory_id))
        )
        if not numbers:
            return ""
        waiting = [
            describe_memory(number, remembered.find(number)) for number in numbers
        ]
        return (
            "Your previous reply asked the user to confirm the deletion of these "
            f"memories: {to_json(waiting)}. If the new message confirms it, call "
            "delete_memory with their number. If not, do not delete them.\n"
        )

    def _describe_permission(self) -> str:
        if not self._context.may_remember_delicate:
            return ""
        return (
            "Your previous reply asked the user whether to remember something "
            "delicate. If the new message agrees, call save_memory with it. If not, do "
            "not save it.\n"
        )

    def _describe_pending_plan(self) -> str:
        plan = self._context.pending_plan
        if plan is None:
            return ""
        return (
            "Your previous reply proposed this plan, which is not saved: "
            f"{to_json(describe_plan(plan))}. If the new message confirms it, call "
            "save_plan. If it asks for a change, call plan_day with the whole plan "
            "again. If not, do not save it.\n"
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
            InvalidPlanError,
            PlanNotConfirmedError,
            InvalidSettingsError,
            InvalidReasonError,
            InvalidMemoryError,
            MemoryNotFoundError,
            UnseenMemoriesError,
            PermissionToRememberError,
            ForgettingNotConfirmedError,
        ) as error:
            return _error(call, str(error))
        except Exception:
            self.failed_while_changing = tool.changes_data
            raise
        return ToolResult(
            call_id=call.id,
            content=to_json(content),
            data_changed=tool.changes_data,
        )


class AssistantTools:
    """Describe the tools to the model and start a session for each message."""

    def __init__(
        self,
        tasks: Tasks,
        preferences: Preferences,
        reasons: ReviewReasons,
        memories: Memories,
    ) -> None:
        self._tasks = tasks
        self._preferences = preferences
        self._reasons = reasons
        self._memories = memories
        self._planner = DayPlanner(tasks)
        self.definitions = [_define(tool) for tool in TOOLS.values()]

    def start(
        self,
        confirmable: Iterable[str] = (),
        pending_plan: DayPlan | None = None,
        may_remember_delicate: bool = False,
    ) -> ToolSession:
        """Create a session in which the model has not seen any task or memory yet.

        Only the tasks and memories in `confirmable` can be deleted, and only
        `pending_plan` can be saved. The memories are read now.
        """
        return ToolSession(
            ToolContext(
                self._tasks,
                self._planner,
                self._preferences,
                self._reasons,
                self._memories,
                NumberedMemories(self._memories.all()),
                pending_plan=pending_plan,
                confirmable=frozenset(confirmable),
                may_remember_delicate=may_remember_delicate,
            )
        )


def _define(tool: type[Tool]) -> ToolDefinition:
    schema = tool.model_json_schema()
    schema.pop("description", None)
    schema.setdefault("required", [])
    return ToolDefinition(tool.name, inspect.getdoc(tool) or "", schema)


def _error(call: ToolCall, reason: str) -> ToolResult:
    return ToolResult(call.id, f"Nothing was changed. {reason}", is_error=True)


def _explain(error: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(map(str, detail['loc'])) or 'arguments'}: {detail['msg']}"
        for detail in error.errors()
    )
