"""Run the evals with the real model, which costs money.

Usage, from the root of the repository:
    uv run --directory api python -m evals.run [--repeat N] [--only NAME]
"""

import argparse
import datetime as dt
import io
import sys
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from adapters.outbound.anthropic_model import AnthropicModel
from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_tasks import MemoryTasks
from application.chat import Chat
from application.history import StoredMessage
from application.model import (
    ChatModel,
    ConversationItem,
    Instructions,
    ModelReply,
    ReplyError,
    ToolDefinition,
)
from application.task_tools import TaskTools
from application.tasks import Tasks
from config import Settings
from domain.day_plan import DayPlan
from domain.task import Task
from evals.cases import CASES, NOW, PREVIOUS, Case, Expected

PARALLEL_CASES = 5


class RecordingModel:
    """Pass everything to another model and remember its replies."""

    def __init__(self, model: ChatModel) -> None:
        self.replies: list[ModelReply] = []
        self._model = model

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        reply = self._model.generate(instructions, tools, conversation, on_text)
        self.replies.append(reply)
        return reply


class RecordingTasks(MemoryTasks):
    """Tasks in memory that can also be listed without a range."""

    def all(self) -> list[Task]:
        return list(self._tasks.values())


@dataclass(frozen=True)
class CaseResult:
    """What happened in a case. There are no problems if it passed."""

    case: Case
    problems: tuple[str, ...]
    reply: str
    tools: tuple[str, ...]
    requests: int
    input_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    output_tokens: int


def run_case(case: Case, model: ChatModel) -> CaseResult:
    """Answer the phrase with its own tasks and compare the result."""
    repository = RecordingTasks()
    for task in case.existing:
        repository.save(task)
    recorder = RecordingModel(model)
    history = MemoryHistory()
    if case.previous:
        question, answer = case.previous
        history.add(
            StoredMessage("user", question, PREVIOUS),
            StoredMessage(
                "assistant",
                answer,
                PREVIOUS,
                deletion_requests=case.deletion_requests,
                plan=case.previous_plan,
            ),
        )
    tools = TaskTools(Tasks(repository, lambda: NOW))
    chat = Chat(recorder, tools, history, lambda: NOW)

    problems = []
    reply, plan = "", None
    try:
        answered = chat.reply(case.message)
        reply, plan = answered.text, answered.plan
    except ReplyError as error:
        problems.append(f"no reply: {type(error).__name__}")

    used = tuple(call.name for r in recorder.replies for call in r.tool_calls)
    problems += compare(case.expected, repository.all())
    problems += compare_plan(case.planned, plan)
    if case.tool and case.tool not in used:
        problems.append(f"{case.tool} was not used")
    if case.asks is not None and case.asks != ("?" in reply):
        problems.append("a question is missing" if case.asks else "it asks something")
    return CaseResult(
        case=case,
        problems=tuple(problems),
        reply=reply,
        tools=used,
        requests=len(recorder.replies),
        input_tokens=sum(r.input_tokens for r in recorder.replies),
        cache_read_tokens=sum(r.cache_read_tokens for r in recorder.replies),
        cache_write_tokens=sum(r.cache_write_tokens for r in recorder.replies),
        output_tokens=sum(r.output_tokens for r in recorder.replies),
    )


def compare(expected: Sequence[Expected], found: Sequence[Task]) -> list[str]:
    """Explain which tasks are missing and which ones should not exist."""
    left = list(found)
    problems = []
    for wanted in expected:
        match = next((task for task in left if _matches(wanted, task)), None)
        if match:
            left.remove(match)
        else:
            problems.append(f"missing: {wanted}")
    return problems + [f"unexpected: {task}" for task in left]


def compare_plan(
    planned: Sequence[tuple[str, dt.time]], plan: DayPlan | None
) -> list[str]:
    """Explain what is missing in the proposed plan, or that there should be none."""
    if not planned:
        return [f"unexpected plan: {plan}"] if plan else []
    proposed = plan.proposed if plan else ()
    return [
        f"not planned from {earliest:%H:%M}: {word}"
        for word, earliest in planned
        if not any(
            word in entry.title.casefold() and entry.time >= earliest
            for entry in proposed
        )
    ]


def _matches(wanted: Expected, task: Task) -> bool:
    return wanted.word in task.title.casefold() and (
        wanted.date,
        wanted.time,
        wanted.duration_minutes,
        wanted.status,
        wanted.whole_week,
    ) == (
        task.date,
        task.time,
        task.duration_minutes,
        task.status,
        task.whole_week,
    )


def run_all(model: ChatModel, repeat: int = 1, only: str | None = None) -> int:
    """Run the cases, show the results and return the exit code."""
    cases = [case for case in CASES if only in (None, case.name)]
    with ThreadPoolExecutor(PARALLEL_CASES) as executor:
        results = list(executor.map(lambda case: run_case(case, model), cases * repeat))

    for result in results:
        print(f"\n{'FAIL' if result.problems else 'ok  '} {result.case.name}")
        print(f"  user:  {result.case.message}")
        print(f"  tools: {', '.join(result.tools) or 'none'}")
        print(f"  reply: {result.reply!r}")
        for problem in result.problems:
            print(f"  {problem}")

    failed = sum(bool(result.problems) for result in results)
    print(f"\n{len(results) - failed} passed, {failed} failed")
    print(
        f"{sum(r.requests for r in results)} requests, "
        f"{sum(r.input_tokens for r in results)} input tokens "
        f"({sum(r.cache_read_tokens for r in results)} read from the cache, "
        f"{sum(r.cache_write_tokens for r in results)} written to it), "
        f"{sum(r.output_tokens for r in results)} output tokens"
    )
    return 1 if failed else 0


def main() -> int:
    """Run the evals with the configured model."""
    parser = argparse.ArgumentParser(description="Run the evals. They cost money.")
    parser.add_argument("--repeat", type=int, default=1, help="times to run each case")
    parser.add_argument("--only", choices=[case.name for case in CASES])
    arguments = parser.parse_args()
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    settings = Settings()
    model = AnthropicModel(
        api_key=settings.anthropic_api_key.get_secret_value(),
        model=settings.chat_model,
    )
    return run_all(model, arguments.repeat, arguments.only)


if __name__ == "__main__":
    sys.exit(main())
