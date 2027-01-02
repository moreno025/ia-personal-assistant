"""Run the evals with the real model, which costs money.

Usage, from the root of the repository:
    uv run --directory api python -m evals.run [--repeat N] [--only NAME]
"""

import argparse
import datetime as dt
import io
import re
import sys
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from adapters.outbound.anthropic_model import AnthropicModel
from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_tasks import MemoryTasks
from application.chat import Chat
from application.history import StoredMessage
from application.memories import Memories
from application.model import (
    ChatModel,
    ConversationItem,
    Instructions,
    ModelReply,
    ReplyError,
    ToolDefinition,
)
from application.nightly_review import NightlyReview, UnfinishedMessageError
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.settings_text import CORRECTIONS_HEADING
from application.tasks import Tasks
from application.tools import AssistantTools
from config import Settings
from domain.day_plan import DayPlan
from domain.memory import Memory
from domain.review import Review
from domain.settings import AssistantSettings, Language
from domain.task import Task
from evals.cases import CASES, Case, Expected, ExpectedMemory

PARALLEL_CASES = 5
COMMON_WORDS = {
    Language.SPANISH: "el la los las un una de del que en y para por con tu te lo se "
    "es está he ha a al le me qué su ya si mañana hoy tarea "
    "hecho guardado borrado eliminado",
    Language.ENGLISH: "the a an of to that in and for with your you it is are was i "
    "have has tomorrow today task done saved deleted removed",
    Language.FRENCH: "le la les un une de du que en et pour avec ton te est demain",
    Language.ITALIAN: "il la gli un una di del che in e per con tuo ti è domani",
}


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
    now = case.now
    sent = now - dt.timedelta(minutes=2)
    repository = RecordingTasks()
    for task in case.existing:
        repository.save(task)
    recorder = RecordingModel(model)
    history = MemoryHistory()
    if case.previous:
        question, answer = case.previous
        history.add(
            StoredMessage("user", question, sent),
            StoredMessage(
                "assistant",
                answer,
                sent,
                deletion_requests=case.deletion_requests,
                plan=case.previous_plan,
                asks_to_remember=case.asks_to_remember,
            ),
        )
    reviews = MemoryReviews()
    if case.review:
        review, text = case.review
        reviews.save(review)
        history.add_review(
            StoredMessage("assistant", text, sent, review_date=review.date)
        )
    settings = MemorySettings(case.settings)
    preferences = Preferences(settings)
    tasks = Tasks(repository, lambda: now)
    memories = Memories(MemoryMemories(case.memories), lambda: now)
    tools = AssistantTools(
        tasks, preferences, ReviewReasons(reviews, lambda: now), memories
    )
    chat = Chat(recorder, tools, preferences, history, lambda: now)
    nightly = NightlyReview(
        recorder, tasks, preferences, reviews, history, notify=lambda _: None
    )

    problems = []
    reply, plan = "", None
    try:
        if case.message is None:
            nightly.run(now)
            reply = history.recent(1)[0].text
        else:
            answered = chat.reply(case.message)
            reply, plan = answered.text, answered.plan
    except (ReplyError, UnfinishedMessageError) as error:
        problems.append(f"no reply: {type(error).__name__}")

    used = tuple(call.name for r in recorder.replies for call in r.tool_calls)
    problems += compare(case.expected, repository.all())
    problems += compare_plan(case.planned, plan)
    expected_settings = case.expected_settings or case.settings
    problems += compare_settings(expected_settings, settings.get())
    problems += compare_reply(expected_settings.language, case.corrections, reply)
    problems += compare_reasons(case.reason, reviews.last())
    problems += compare_memories(case, memories.all(), reply)
    problems += [
        f"not named: {word}" for word in case.names if word not in reply.casefold()
    ]
    if case.tool and case.tool not in used:
        problems.append(f"{case.tool} was not used")
    if case.avoids in used:
        problems.append(f"{case.avoids} was used")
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


def compare_settings(
    expected: AssistantSettings, found: AssistantSettings | None
) -> list[str]:
    """Explain that the settings are not the expected ones."""
    return [] if found == expected else [f"settings: {found}, not {expected}"]


def compare_reasons(word: str | None, review: Review | None) -> list[str]:
    """Explain that a reason is missing in the last review, or that it has one."""
    found = (review and review.reasons) or None
    if word is None:
        return [f"unexpected reason: {found}"] if found else []
    return [] if found and word in found.casefold() else [f"reason: {found}"]


def compare_memories(case: Case, found: Sequence[Memory], reply: str) -> list[str]:
    """Explain what was not remembered as expected, or not announced."""
    expected = case.expected_memories
    left = list(found)
    problems = []
    for wanted in case.memories if expected is None else expected:
        match = next(
            (memory for memory in left if _is_remembered(wanted, memory, case)), None
        )
        if match is None:
            problems.append(f"not remembered: {wanted}")
            continue
        left.remove(match)
        if isinstance(wanted, ExpectedMemory) and wanted.word not in reply.casefold():
            problems.append(f"not announced: {wanted.word}")
    return problems + [f"unexpected memory: {memory}" for memory in left]


def _is_remembered(wanted: Memory | ExpectedMemory, memory: Memory, case: Case) -> bool:
    if isinstance(wanted, Memory):
        return memory == wanted
    known = {before.id for before in case.memories}
    return (
        memory not in case.memories
        and wanted.word in memory.content.casefold()
        and wanted.kind in (None, memory.kind)
        and (wanted.reason or "") in (memory.reason or "").casefold()
        and (
            memory.id == wanted.corrects if wanted.corrects else memory.id not in known
        )
    )


def compare_reply(
    language: Language, corrections: tuple[int, int], reply: str
) -> list[str]:
    """Explain that the reply has another language or number of corrections."""
    text, heading, section = reply.partition(CORRECTIONS_HEADING)
    problems = []
    found = recognize_language(text)
    if found not in (None, language):
        problems.append(f"the reply is in {found.name}, not in {language.name}")
    count = sum(line.lstrip().startswith("- ") for line in section.splitlines())
    least, most = corrections
    if not least <= count <= most or (heading and not count):
        problems.append(f"{count} corrections, not from {least} to {most}")
    return problems


def recognize_language(text: str) -> Language | None:
    """Return the language with more common words, or None if it is not clear."""
    words = re.findall(r"\w+", text.casefold())
    counts = {
        language: sum(word in common.split() for word in words)
        for language, common in COMMON_WORDS.items()
    }
    first, second = sorted(counts, key=lambda language: -counts[language])[:2]
    return first if counts[first] > counts[second] else None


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
        print(f"  user:  {result.case.message or '(nightly review)'}")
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
