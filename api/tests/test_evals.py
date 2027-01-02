"""Test the runner of the evals with a fake model: no network, no cost."""

import datetime as dt
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any

import pytest

from application.model import (
    ConversationItem,
    Instructions,
    ModelReply,
    ModelUnavailableError,
    ToolCall,
    ToolDefinition,
    ToolResults,
    UserMessage,
)
from application.settings_tools import ChangeSettings
from domain.day_plan import DayPlan, PlanEntry
from domain.memory import Memory, MemoryKind
from domain.settings import AssistantSettings, Language, Level
from domain.task import Task
from evals import run
from evals.cases import (
    BANK,
    BANK_KEPT,
    CASES,
    NIGHT,
    REVIEWED,
    WEDNESDAY,
    Case,
    Expected,
    ExpectedMemory,
)

CASE = Case("case", "Mañana a las 10", (Expected("dentista", WEDNESDAY, dt.time(10)),))
NO_CHANGES = Case("case", "Tengo que comprar leche", ())


class FakeModel:
    """Create the given task, if any, and then reply."""

    def __init__(self, **task: Any) -> None:
        self._task = task

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        if self._task and len(conversation) == 1:
            arguments = {
                "date": "2027-03-10",
                "time": None,
                "duration_minutes": None,
                "whole_week": False,
            }
            call = ToolCall("call", "create_task", arguments | self._task)
            return ModelReply("", "tools", 10, 2, (call,))
        return ModelReply("Hecho", "finished", 10, 2)


class DeletingModel:
    """Ask to delete a task once and then reply."""

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        if isinstance(conversation[-1], UserMessage):
            call = ToolCall("call", "delete_task", {"task_id": "t1"})
            return ModelReply("", "tools", 10, 2, (call,))
        return ModelReply("Hecho", "finished", 10, 2)


class BrokenModel:
    """Fail as if the provider were not available."""

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        raise ModelUnavailableError


def test_expected_result_passes_and_counts_its_tokens() -> None:
    result = run.run_case(CASE, FakeModel(title="Ir al Dentista", time="10:00"))

    assert result.problems == ()
    assert result.tools == ("create_task",)
    assert (result.requests, result.input_tokens, result.output_tokens) == (2, 20, 4)


def test_different_result_explains_what_is_missing_and_unexpected() -> None:
    result = run.run_case(CASE, FakeModel(title="Dentista", time="11:00"))

    missing, unexpected = result.problems
    assert missing.startswith("missing: ")
    assert unexpected.startswith("unexpected: ")


def test_unwanted_change_fails() -> None:
    assert run.run_case(NO_CHANGES, FakeModel()).problems == ()
    assert run.run_case(NO_CHANGES, FakeModel(title="Leche")).problems


def test_deletion_only_works_when_it_was_asked_before() -> None:
    dentist = Task("t1", "Dentista", WEDNESDAY)
    not_asked = Case("case", "Sí", (), existing=(dentist,))
    asked = Case(
        "case",
        "Sí",
        (),
        existing=(dentist,),
        previous=("Borra el dentista", "¿Lo borro?"),
        deletion_requests=("t1",),
    )

    [problem] = run.run_case(not_asked, DeletingModel()).problems
    assert problem.startswith("unexpected: ")
    assert run.run_case(asked, DeletingModel()).problems == ()


def test_plan_must_have_its_tasks_and_must_not_be_unexpected() -> None:
    plan = DayPlan(
        WEDNESDAY,
        dt.time(9),
        dt.time(21),
        (PlanEntry("t1", "Ir al gimnasio", dt.time(17), 60),),
    )

    assert run.compare_plan((), None) == []
    assert run.compare_plan([("gimnasio", dt.time(17))], plan) == []
    assert run.compare_plan([("gimnasio", dt.time(17, 1))], plan)
    assert run.compare_plan([("leche", dt.time(9))], plan)
    assert run.compare_plan([("leche", dt.time(9))], None)
    assert run.compare_plan((), plan)


def test_provider_error_and_unused_tool_fail() -> None:
    agenda = Case("case", "¿Qué tengo?", (), tool="view_agenda")

    assert run.run_case(NO_CHANGES, BrokenModel()).problems == (
        "no reply: ModelUnavailableError",
    )
    assert run.run_case(agenda, FakeModel()).problems == ("view_agenda was not used",)


def test_question_is_required_or_forbidden() -> None:
    must_ask = Case("case", "Mañana tengo dentista", (), asks=True)
    must_not_ask = Case("case", "Mañana tengo que comprar pan", (), asks=False)

    assert run.run_case(must_ask, FakeModel()).problems == ("a question is missing",)
    assert run.run_case(must_not_ask, FakeModel()).problems == ()


@pytest.mark.parametrize(("case", "exit_code"), [(NO_CHANGES, 0), (CASE, 1)])
def test_exit_code_tells_if_any_case_failed(
    case: Case,
    exit_code: int,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(run, "CASES", (NO_CHANGES, case))

    assert run.run_all(FakeModel()) == exit_code
    assert f"{2 - exit_code} passed, {exit_code} failed" in capsys.readouterr().out


def test_a_single_case_can_be_repeated(capsys: pytest.CaptureFixture[str]) -> None:
    run.run_all(FakeModel(), repeat=3, only="no_day")

    assert "0 passed, 3 failed" in capsys.readouterr().out


def test_there_are_between_10_and_40_cases_with_different_names() -> None:
    assert 10 <= len(CASES) <= 40
    assert len({case.name for case in CASES}) == len(CASES)


class TalkingModel:
    """Call the given tools, one in each request, and then reply always the same."""

    def __init__(self, text: str, *calls: ToolCall) -> None:
        self._text = text
        self._calls = calls

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        done = sum(isinstance(item, ToolResults) for item in conversation)
        if done < len(self._calls):
            return ModelReply("", "tools", 10, 2, (self._calls[done],))
        return ModelReply(self._text, "finished", 10, 2)


@pytest.mark.parametrize(
    ("text", "problems"),
    [
        ("¿Qué hacemos con lo del banco?", ()),
        ("¿Qué hacemos con lo que queda?", ("not named: banco",)),
        ("Has dejado lo del banco para otro día.", ("a question is missing",)),
        ("What do we do with the banco?", ("the reply is in ENGLISH, not in SPANISH",)),
        ("", ("no reply: UnfinishedMessageError", "not named: banco")),
    ],
)
def test_message_of_a_review_is_judged(text: str, problems: tuple[str, ...]) -> None:
    case = Case(
        "case",
        None,
        (BANK_KEPT,),
        existing=(BANK,),
        asks=True if text else None,
        now=NIGHT,
        names=("banco",),
    )

    assert run.run_case(case, TalkingModel(text)).problems == problems


def test_reason_must_be_saved_only_if_it_is_expected() -> None:
    call = ToolCall("1", "save_review_reasons", {"reason": "Salí tarde del Trabajo"})
    with_reason = Case("case", "...", (), review=REVIEWED, now=NIGHT, reason="trabajo")
    without = Case("case", "...", (), review=REVIEWED, now=NIGHT)
    saves, forgets = TalkingModel("Vale", call), TalkingModel("Vale")

    assert run.run_case(with_reason, saves).problems == ()
    assert run.run_case(without, forgets).problems == ()
    assert run.run_case(with_reason, forgets).problems == ("reason: None",)
    [problem] = run.run_case(without, saves).problems
    assert problem.startswith("unexpected reason: ")


SPANISH_REPLY = "He guardado la tarea para mañana."
ENGLISH_REPLY = "I have saved the task for tomorrow."


def with_corrections(number: int) -> str:
    lines = '- "I go" → "I went": con "yesterday" se usa el pasado.\n' * number
    return f"{ENGLISH_REPLY}\n\n**Correcciones**\n{lines}"


def test_changed_settings_must_be_the_expected_ones() -> None:
    english = AssistantSettings(Language.ENGLISH, True, {Language.ENGLISH: Level.B1})

    assert run.compare_settings(english, english) == []
    assert run.compare_settings(english, AssistantSettings())
    assert run.compare_settings(AssistantSettings(), None)


@pytest.mark.parametrize(
    ("text", "language"),
    [
        (SPANISH_REPLY, Language.SPANISH),
        (ENGLISH_REPLY, Language.ENGLISH),
        ("Done! «Comprar pan» is saved for tomorrow.", Language.ENGLISH),
        ("«Cita» se dice «appointment» en inglés.", Language.SPANISH),
        ("De acuerdo, a partir de ahora le trataré de usted.", Language.SPANISH),
        ("Vale", None),
    ],
)
def test_language_is_recognized_by_its_common_words(
    text: str, language: Language | None
) -> None:
    assert run.recognize_language(text) is language


def test_reply_in_another_language_fails() -> None:
    assert run.compare_reply(Language.SPANISH, (0, 0), SPANISH_REPLY) == []
    assert run.compare_reply(Language.ENGLISH, (0, 0), SPANISH_REPLY)


@pytest.mark.parametrize(
    ("number", "allowed", "passes"),
    [
        (1, (1, 2), True),
        (2, (1, 2), True),
        (3, (1, 2), False),
        (1, (0, 0), False),
        (0, (0, 0), False),
    ],
)
def test_corrections_are_counted(
    number: int, allowed: tuple[int, int], passes: bool
) -> None:
    problems = run.compare_reply(Language.ENGLISH, allowed, with_corrections(number))

    assert (problems == []) is passes


def test_missing_corrections_fail() -> None:
    assert run.compare_reply(Language.ENGLISH, (1, 2), ENGLISH_REPLY)


def test_unwanted_change_of_the_settings_fails() -> None:
    class ChangingModel(DeletingModel):
        def generate(
            self,
            instructions: Instructions,
            tools: Sequence[ToolDefinition],
            conversation: Sequence[ConversationItem],
            on_text: Callable[[str], None],
        ) -> ModelReply:
            if isinstance(conversation[-1], UserMessage):
                keep = dict.fromkeys(ChangeSettings.model_fields)
                call = ToolCall("call", "change_settings", keep | {"language": "en"})
                return ModelReply("", "tools", 10, 2, (call,))
            return ModelReply("Hecho", "finished", 10, 2)

    [problem] = run.run_case(NO_CHANGES, ChangingModel()).problems
    assert problem.startswith("settings: ")


VIEW = ToolCall("1", "view_memories", {})
COFFEE = Memory("m1", MemoryKind.TASTE, "Le encanta el café")
NO_COFFEE = ExpectedMemory("café", MemoryKind.TASTE, corrects="m1")
TEA = ExpectedMemory("té", MemoryKind.TASTE, reason="abuela")


def saves(content: str, reply: str, **changes: Any) -> TalkingModel:
    arguments: dict[str, Any] = {"kind": "taste", "content": content, "reason": None}
    arguments |= {"delicate": False, "replaces": None} | changes
    return TalkingModel(reply, VIEW, ToolCall("2", "save_memory", arguments))


@pytest.mark.parametrize(
    ("expected", "model", "problems"),
    [
        (None, TalkingModel("Vale"), []),
        (None, saves("Le gusta el té", "Apuntado"), ["unexpected memory"]),
        (
            (COFFEE, TEA),
            saves("Le gusta el té", "Me apunto lo del té", reason="Por mi abuela"),
            [],
        ),
        (
            (COFFEE, TEA),
            saves("Le gusta el té", "Hecho", reason="Por mi abuela"),
            ["not announced"],
        ),
        (
            (COFFEE, TEA),
            saves("Le gusta el té", "Me apunto lo del té"),
            ["not remembered", "unexpected memory"],
        ),
        ((NO_COFFEE,), saves("Ya no toma café", "Sin café", replaces=1), []),
        (
            (NO_COFFEE,),
            saves("Ya no toma café", "Sin café"),
            ["not remembered", "unexpected memory", "unexpected memory"],
        ),
        (
            (NO_COFFEE,),
            TalkingModel("Sin café"),
            ["not remembered", "unexpected memory"],
        ),
    ],
)
def test_memories_must_be_the_expected_ones_and_announced(
    expected: tuple[Memory | ExpectedMemory, ...] | None,
    model: TalkingModel,
    problems: list[str],
) -> None:
    case = Case("case", "...", (), memories=(COFFEE,), expected_memories=expected)

    found = run.run_case(case, model).problems

    assert [problem.partition(":")[0] for problem in found] == problems


def test_tool_that_must_be_avoided_fails() -> None:
    case = Case("case", "...", (), memories=(COFFEE,), avoids="view_memories")

    assert run.run_case(case, TalkingModel("Vale")).problems == ()
    assert run.run_case(case, TalkingModel("Vale", VIEW)).problems == (
        "view_memories was used",
    )


def test_delicate_memory_needs_the_question_before() -> None:
    model = saves("Es alérgico al polen", "Recuerdo lo del polen", delicate=True)
    asked = Case(
        "case",
        "Sí",
        (),
        previous=("Soy alérgico al polen", "¿Lo recuerdo?"),
        asks_to_remember=True,
        expected_memories=(ExpectedMemory("polen"),),
    )

    assert run.run_case(asked, model).problems == ()
    assert run.run_case(replace(asked, asks_to_remember=False), model).problems
