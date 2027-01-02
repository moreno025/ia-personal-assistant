"""Test the chat use case with a fake model and tasks in memory."""

import datetime as dt
import json
import logging
from collections.abc import Callable, Sequence
from typing import Any, Literal
from zoneinfo import ZoneInfo

import pytest

from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_tasks import MemoryTasks
from application.chat import (
    INSTRUCTIONS,
    Chat,
    ChatEvent,
    IncompleteReplyError,
    Reply,
    TextDiscarded,
    TextWritten,
    UnexpectedReplyError,
    describe_dates,
)
from application.history import StoredMessage
from application.memories import Memories
from application.model import (
    AssistantMessage,
    ConversationItem,
    DataUnavailableError,
    Instructions,
    ModelReply,
    ModelUnavailableError,
    ReplyError,
    ToolCall,
    ToolDefinition,
    ToolResults,
    UserMessage,
)
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.settings_text import describe_settings
from application.settings_tools import ChangeSettings
from application.storage import StorageUnavailableError
from application.tasks import Tasks
from application.tools import AssistantTools
from domain.memory import Memory, MemoryKind
from domain.settings import AssistantSettings, Casualness, Language, Level
from domain.task import Task

MADRID = ZoneInfo("Europe/Madrid")
NOW = dt.datetime(2030, 1, 15, 18, 5, tzinfo=MADRID)
TOMORROW = dt.date(2030, 1, 16)


def finished(text: str = "Hola, ¿qué tal?") -> ModelReply:
    return ModelReply(text, "finished", input_tokens=50, output_tokens=20)


def asks_for(*calls: ToolCall) -> ModelReply:
    return ModelReply("Voy", "tools", 50, 20, calls)


def create(title: str = "Dentista", **changes: Any) -> ToolCall:
    arguments: dict[str, Any] = {"title": title, "date": "2030-01-16", "time": "10:00"}
    arguments |= {"duration_minutes": None, "whole_week": False} | changes
    return ToolCall(f"id of {title}", "create_task", arguments)


def view() -> ToolCall:
    return ToolCall("view", "view_agenda", {"start": "2030-01-16", "end": "2030-01-16"})


class FakeModel:
    """Return the given replies in order and remember what it received."""

    def __init__(self, *replies: ModelReply | ReplyError) -> None:
        self.received: list[tuple[Instructions, list[ConversationItem]]] = []
        self._replies = list(replies)

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        assert len(tools) == 14
        self.received.append((instructions, list(conversation)))
        reply = self._replies.pop(0)
        if isinstance(reply, ReplyError):
            raise reply
        if reply.text:
            on_text(reply.text)
        return reply

    def last_results(self) -> ToolResults:
        last = self.received[-1][1][-1]
        assert isinstance(last, ToolResults)
        return last


@pytest.fixture
def tasks() -> Tasks:
    return Tasks(MemoryTasks(), lambda: NOW)


def create_chat(
    model: FakeModel,
    tasks: Tasks,
    history: MemoryHistory | None = None,
    settings: MemorySettings | None = None,
    now: Callable[[], dt.datetime] = lambda: NOW,
    memories: MemoryMemories | None = None,
) -> Chat:
    preferences = Preferences(settings or MemorySettings())
    tools = AssistantTools(
        tasks,
        preferences,
        ReviewReasons(MemoryReviews(), lambda: NOW),
        Memories(MemoryMemories() if memories is None else memories, lambda: NOW),
    )
    return Chat(model, tools, preferences, history or MemoryHistory(), now)


def titles(tasks: Tasks) -> list[str]:
    return [task.title for task in tasks.agenda(TOMORROW, TOMORROW)]


def test_returns_the_reply_when_no_tool_is_needed(tasks: Tasks) -> None:
    model = FakeModel(finished())

    assert create_chat(model, tasks).reply("Hola").text == "Hola, ¿qué tal?"
    assert len(model.received) == 1


def test_previous_messages_are_sent_dated_and_without_their_tools(
    tasks: Tasks,
) -> None:
    model = FakeModel(asks_for(create()), finished(), finished())
    chat = create_chat(model, tasks)

    chat.reply("Mañana tengo dentista a las 10")
    chat.reply("¿Cómo me llamo?")

    instructions, conversation = model.received[-1]
    assert instructions == Instructions(
        INSTRUCTIONS, describe_dates(NOW) + describe_settings(AssistantSettings())
    )
    assert conversation == [
        UserMessage("[Tuesday 2030-01-15 18:05] Mañana tengo dentista a las 10"),
        AssistantMessage("Hola, ¿qué tal?"),
        UserMessage("¿Cómo me llamo?"),
    ]


def test_only_the_last_20_messages_are_sent(tasks: Tasks) -> None:
    history = MemoryHistory()
    for number in range(15):
        history.add(
            StoredMessage("user", f"P{number}", NOW),
            StoredMessage("assistant", f"R{number}", NOW),
        )
    model = FakeModel(finished())

    create_chat(model, tasks, history).reply("Hola")

    conversation = model.received[0][1]
    assert len(conversation) == 21
    assert conversation[0] == UserMessage("[Tuesday 2030-01-15 18:05] P5")
    assert conversation[-2:] == [AssistantMessage("R14"), UserMessage("Hola")]


REVIEW = StoredMessage(
    "assistant",
    "¿Qué hacemos con el banco?",
    dt.datetime(2030, 1, 14, 22, 31, tzinfo=MADRID),
    review_date=dt.date(2030, 1, 14),
)
REVIEW_SENT = [
    UserMessage(
        "[Monday 2030-01-14 22:31] (Nightly review. The user has not written anything.)"
    ),
    AssistantMessage("¿Qué hacemos con el banco?"),
]


def test_review_is_sent_dated_after_a_note_without_a_question(tasks: Tasks) -> None:
    history = MemoryHistory()
    history.add_review(REVIEW)
    model = FakeModel(finished(), finished())
    chat = create_chat(model, tasks, history)

    chat.reply("Lo del banco, hoy")
    chat.reply("Gracias")

    assert model.received[0][1] == [*REVIEW_SENT, UserMessage("Lo del banco, hoy")]
    assert model.received[1][1] == [
        *REVIEW_SENT,
        UserMessage("[Tuesday 2030-01-15 18:05] Lo del banco, hoy"),
        AssistantMessage("Hola, ¿qué tal?"),
        UserMessage("Gracias"),
    ]


def test_reply_whose_question_is_not_among_the_last_20_is_left_out(
    tasks: Tasks,
) -> None:
    history = MemoryHistory()
    for number in range(12):
        if number == 11:
            history.add_review(REVIEW)
        history.add(
            StoredMessage("user", f"P{number}", NOW),
            StoredMessage("assistant", f"R{number}", NOW),
        )
    assert history.recent(20)[0].text == "R2"
    model = FakeModel(finished())

    create_chat(model, tasks, history).reply("Hola")

    conversation = model.received[0][1]
    assert conversation[0] == UserMessage("[Tuesday 2030-01-15 18:05] P3")
    assert conversation[-5:-3] == REVIEW_SENT
    # 19 messages, the note of the review and the new one.
    assert len(conversation) == 21


def test_deletion_that_a_review_interrupts_is_asked_again(tasks: Tasks) -> None:
    task = tasks.create("Dentista", TOMORROW)
    history = MemoryHistory()
    model = FakeModel(
        asks_for(deletion(task)),
        finished("¿La borro?"),
        asks_for(deletion(task)),
        finished("¿La borro?"),
    )
    chat = create_chat(model, tasks, history)

    chat.reply("Borra el dentista")
    history.add_review(REVIEW)
    reply = chat.reply("Sí, bórralo")

    assert titles(tasks) == ["Dentista"]
    assert reply.awaits_deletion


def test_log_has_the_name_of_the_tool_but_not_the_reason(
    tasks: Tasks, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    call = ToolCall("1", "save_review_reasons", {"reason": "motivo privado"})
    model = FakeModel(asks_for(call), finished())

    create_chat(model, tasks).reply("No he podido por un motivo privado")

    assert "name=save_review_reasons ok=False" in caplog.text
    assert "privado" not in caplog.text


def test_previous_messages_have_the_date_of_the_user(tasks: Tasks) -> None:
    history = MemoryHistory()
    late_in_utc = dt.datetime(2030, 1, 13, 23, 30, tzinfo=dt.UTC)
    history.add(
        StoredMessage("user", "Mañana dentista", late_in_utc),
        StoredMessage("assistant", "Vale", late_in_utc),
    )
    model = FakeModel(finished())

    create_chat(model, tasks, history).reply("Hola")

    assert model.received[0][1][0] == UserMessage(
        "[Monday 2030-01-14 00:30] Mañana dentista"
    )


def test_answered_message_is_stored_with_all_its_tokens(tasks: Tasks) -> None:
    history = MemoryHistory()
    model = FakeModel(asks_for(create()), finished("Guardado"))

    create_chat(model, tasks, history).reply("Mañana dentista a las 10")

    assert history.recent(20) == [
        StoredMessage("user", "Mañana dentista a las 10", NOW),
        StoredMessage("assistant", "Guardado", NOW, 100, 40),
    ]


@pytest.mark.parametrize(
    "failure", [ModelUnavailableError(), ModelReply("A medias", "incomplete", 1, 1)]
)
def test_failed_message_is_not_stored(
    failure: ModelReply | ReplyError, tasks: Tasks
) -> None:
    history = MemoryHistory()

    with pytest.raises(ReplyError):
        create_chat(FakeModel(failure), tasks, history).reply("Hola")

    assert history.recent(20) == []


def deletion(task: Task) -> ToolCall:
    return ToolCall("delete", "delete_task", {"task_id": task.id})


def test_deletion_needs_the_next_message_even_after_a_restart(tasks: Tasks) -> None:
    task = tasks.create("Dentista", TOMORROW)
    history = MemoryHistory()
    model = FakeModel(asks_for(deletion(task)), finished("¿La borro?"))
    create_chat(model, tasks, history).reply("Borra el dentista")
    assert titles(tasks) == ["Dentista"]

    after_restart = FakeModel(asks_for(deletion(task)), finished("Borrada"))
    create_chat(after_restart, tasks, history).reply("Sí")

    assert task.id not in model.received[0][0].current
    assert task.id in after_restart.received[0][0].current
    assert after_restart.received[0][0].fixed == INSTRUCTIONS
    assert titles(tasks) == []


def test_deletion_expires_if_the_next_message_does_not_confirm_it(
    tasks: Tasks,
) -> None:
    task = tasks.create("Dentista", TOMORROW)
    model = FakeModel(
        asks_for(deletion(task)),
        finished("¿La borro?"),
        finished("Hace sol"),
        asks_for(deletion(task)),
        finished("¿La borro?"),
    )
    chat = create_chat(model, tasks)

    for message in ("Borra el dentista", "¿Qué tiempo hace?", "Sí, bórrala"):
        chat.reply(message)

    assert titles(tasks) == ["Dentista"]
    assert model.last_results().results[0].is_error


class BrokenTasks(MemoryTasks):
    """Fail in one operation, as if the database had stopped."""

    def __init__(self, broken: str) -> None:
        super().__init__()
        self._broken = broken

    def save(self, task: Task) -> None:
        if self._broken == "save":
            raise StorageUnavailableError
        super().save(task)

    def between(self, start: dt.date, end: dt.date) -> list[Task]:
        if self._broken == "between":
            raise StorageUnavailableError
        return super().between(start, end)


@pytest.mark.parametrize(
    ("broken", "call", "changes_saved"),
    [("save", create(), True), ("between", view(), False)],
)
def test_storage_failure_in_a_tool_stops_and_tells_if_something_may_have_changed(
    broken: str,
    call: ToolCall,
    changes_saved: bool,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    tasks = Tasks(BrokenTasks(broken), lambda: NOW)
    model = FakeModel(asks_for(call), finished())
    history = MemoryHistory()

    with pytest.raises(DataUnavailableError) as error:
        create_chat(model, tasks, history).reply("Mañana dentista")

    assert error.value.changes_saved is changes_saved
    assert len(model.received) == 1
    assert history.recent(20) == []
    assert f"name={call.name} ok=False" in caplog.text


def test_model_is_not_called_if_the_history_cannot_be_read(tasks: Tasks) -> None:
    class BrokenHistory(MemoryHistory):
        def recent(self, limit: int) -> list[StoredMessage]:
            raise StorageUnavailableError

    model = FakeModel(finished())

    with pytest.raises(DataUnavailableError) as error:
        create_chat(model, tasks, BrokenHistory()).reply("Hola")

    assert not error.value.changes_saved
    assert model.received == []


def test_instructions_match_what_the_assistant_can_do() -> None:
    assert "cannot delete" not in INSTRUCTIONS
    assert "do not remember" not in INSTRUCTIONS
    assert "needs a confirmation" in INSTRUCTIONS
    assert "answer to your last question" in INSTRUCTIONS


def test_dates_include_now_and_the_next_14_days() -> None:
    lines = describe_dates(NOW).splitlines()

    assert lines[0] == "Now it is Tuesday 2030-01-15, 18:05 (Europe/Madrid)."
    assert lines[2] == "- Wednesday 2030-01-16"
    assert lines[-1] == "- Tuesday 2030-01-29"
    assert len(lines) == 2 + 14


def test_date_changes_after_midnight_without_creating_the_chat_again(
    tasks: Tasks,
) -> None:
    model = FakeModel(finished(), finished())
    now = NOW
    chat = create_chat(model, tasks, now=lambda: now)

    chat.reply("Hola")
    now += dt.timedelta(hours=6)
    chat.reply("Hola")

    first, second = (instructions for instructions, _ in model.received)
    assert "Now it is Tuesday 2030-01-15" in first.current
    assert "Now it is Wednesday 2030-01-16, 00:05" in second.current
    assert first.fixed == second.fixed


def test_runs_the_tool_and_returns_only_the_final_text(tasks: Tasks) -> None:
    first = asks_for(create())
    model = FakeModel(first, finished("Guardado"))

    reply = create_chat(model, tasks).reply("Mañana dentista a las 10")

    assert reply.text == "Guardado"

    assert titles(tasks) == ["Dentista"]
    conversation = model.received[1][1]
    assert conversation[:2] == [UserMessage("Mañana dentista a las 10"), first]
    [result] = model.last_results().results
    assert json.loads(result.content)["title"] == "Dentista"


def test_a_tool_can_use_the_result_of_the_previous_one(tasks: Tasks) -> None:
    task = tasks.create("Dentista", TOMORROW)
    complete = ToolCall("done", "complete_task", {"task_id": task.id})
    model = FakeModel(asks_for(view()), asks_for(complete), finished("Hecho"))

    assert create_chat(model, tasks).reply("Ya fui al dentista").text == "Hecho"

    assert [len(conversation) for _, conversation in model.received] == [1, 3, 5]
    assert tasks.agenda(TOMORROW, TOMORROW)[0].status == "done"


def test_results_of_one_reply_go_together_with_their_errors(tasks: Tasks) -> None:
    model = FakeModel(
        asks_for(create("Compra", time="25:00"), create("Dentista")), finished()
    )

    create_chat(model, tasks).reply("Mañana compra y dentista")

    results = model.last_results().results
    assert [(result.call_id, result.is_error) for result in results] == [
        ("id of Compra", True),
        ("id of Dentista", False),
    ]
    assert titles(tasks) == ["Dentista"]


def test_only_ten_calls_run_even_in_several_replies(tasks: Tasks) -> None:
    calls = [create(str(number)) for number in range(12)]
    model = FakeModel(asks_for(*calls[:9]), asks_for(*calls[9:]), finished())

    create_chat(model, tasks).reply("Mañana doce cosas")

    assert len(titles(tasks)) == 10
    results = model.last_results().results
    assert [result.is_error for result in results] == [False, True, True]
    assert "limit of 10" in results[-1].content


def test_sixth_request_is_the_last_and_its_calls_do_not_run(tasks: Tasks) -> None:
    replies = [asks_for(create(str(number))) for number in range(7)]
    model = FakeModel(*replies)

    with pytest.raises(IncompleteReplyError):
        create_chat(model, tasks).reply("Mañana muchas cosas")

    assert len(model.received) == 6
    assert titles(tasks) == ["0", "1", "2", "3", "4"]


@pytest.mark.parametrize(
    ("text", "outcome"),
    [("A medias", "incomplete"), ("", "finished"), (" \n", "finished")],
)
def test_unfinished_reply_runs_nothing_but_its_tokens_are_logged(
    text: str,
    outcome: Literal["finished", "incomplete"],
    tasks: Tasks,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    unfinished = ModelReply(
        text, outcome, 50, 20, (create(),), cache_read_tokens=30, cache_write_tokens=5
    )
    model = FakeModel(unfinished)

    with pytest.raises(IncompleteReplyError):
        create_chat(model, tasks).reply("Hola")

    assert titles(tasks) == []
    assert "input_tokens=50 output_tokens=20" in caplog.text
    assert "cache_read_tokens=30 cache_write_tokens=5" in caplog.text


@pytest.mark.parametrize(
    ("call", "changes_saved"),
    [(create(), True), (create(time="25:00"), False), (view(), False)],
)
@pytest.mark.parametrize(
    "failure", [ModelUnavailableError, lambda: ModelReply("", "incomplete", 1, 1)]
)
def test_error_tells_if_changes_were_saved_and_keeps_them(
    call: ToolCall, changes_saved: bool, failure: Any, tasks: Tasks
) -> None:
    model = FakeModel(asks_for(call), failure())

    with pytest.raises(ReplyError) as error:
        create_chat(model, tasks).reply("Mañana dentista")

    assert error.value.changes_saved is changes_saved
    assert titles(tasks) == (["Dentista"] if changes_saved else [])


def test_log_has_tools_and_tokens_but_nothing_private(
    tasks: Tasks, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    invented = ToolCall("call", "nombre privado", {})
    model = FakeModel(
        asks_for(create("título privado"), create(time="hora privada"), invented),
        finished("respuesta privada"),
    )

    history = MemoryHistory()
    history.add(
        StoredMessage("user", "pregunta privada", NOW),
        StoredMessage("assistant", "contestación privada", NOW),
    )
    create_chat(model, tasks, history).reply("mensaje privado")

    assert "input_tokens=50 output_tokens=20" in caplog.text
    assert "name=create_task ok=True" in caplog.text
    assert "name=create_task ok=False" in caplog.text
    assert "name=unknown ok=False" in caplog.text
    assert "privad" not in caplog.text
    assert "2030-01-16" not in caplog.text


def test_new_task_waits_until_the_model_sees_the_ones_of_that_day(
    tasks: Tasks,
) -> None:
    tasks.create("Dentista", TOMORROW)
    model = FakeModel(
        asks_for(create("Compra")), asks_for(create("Compra")), finished()
    )

    create_chat(model, tasks).reply("Mañana a las 10, compra")

    first, second = (
        item for item in model.received[-1][1] if isinstance(item, ToolResults)
    )
    assert first.results[0].is_error
    assert "Dentista" in first.results[0].content
    assert not second.results[0].is_error
    assert titles(tasks) == ["Dentista", "Compra"]


def test_calls_of_the_same_reply_do_not_count_as_seen(tasks: Tasks) -> None:
    tasks.create("Dentista", TOMORROW)
    model = FakeModel(
        asks_for(view(), create("Compra"), create("Gimnasio")), finished()
    )

    create_chat(model, tasks).reply("Mañana compra y gimnasio")

    results = model.last_results().results
    assert [result.is_error for result in results] == [False, True, True]
    assert titles(tasks) == ["Dentista"]


def test_task_is_created_at_once_after_viewing_that_day(tasks: Tasks) -> None:
    tasks.create("Dentista", TOMORROW)
    model = FakeModel(asks_for(view()), asks_for(create("Compra")), finished())

    create_chat(model, tasks).reply("Mañana compra")

    assert titles(tasks) == ["Dentista", "Compra"]


def test_each_message_starts_without_having_seen_any_task(tasks: Tasks) -> None:
    model = FakeModel(
        asks_for(create("Compra")), finished(), asks_for(create("Gimnasio")), finished()
    )
    chat = create_chat(model, tasks)

    chat.reply("Mañana compra")
    chat.reply("Mañana gimnasio")

    assert model.last_results().results[0].is_error
    assert titles(tasks) == ["Compra"]


def test_done_tasks_do_not_stop_a_new_one(tasks: Tasks) -> None:
    tasks.complete(tasks.create("Dentista", TOMORROW).id)
    model = FakeModel(asks_for(create("Compra")), finished())

    create_chat(model, tasks).reply("Mañana compra")

    assert len(titles(tasks)) == 2


def test_discard_separates_the_text_before_a_tool_from_the_reply(
    tasks: Tasks,
) -> None:
    model = FakeModel(asks_for(create()), finished("Guardado"))
    events: list[ChatEvent] = []

    reply = create_chat(model, tasks).reply("Mañana dentista", events.append)

    assert events == [TextWritten("Voy"), TextDiscarded(), TextWritten("Guardado")]
    assert reply == Reply("Guardado", NOW, awaits_deletion=False)


def test_there_is_no_discard_if_a_tool_comes_without_text(tasks: Tasks) -> None:
    silent = ModelReply("", "tools", 50, 20, (create(),))
    events: list[ChatEvent] = []

    create_chat(FakeModel(silent, finished("Guardado")), tasks).reply(
        "Mañana dentista", events.append
    )

    assert events == [TextWritten("Guardado")]


def test_text_of_the_sixth_request_is_also_discarded(tasks: Tasks) -> None:
    model = FakeModel(*[asks_for(view()) for _ in range(6)])
    events: list[ChatEvent] = []

    with pytest.raises(IncompleteReplyError):
        create_chat(model, tasks).reply("Mañana muchas cosas", events.append)

    assert events == [TextWritten("Voy"), TextDiscarded()] * 6


def test_reply_tells_if_it_waits_for_a_deletion_and_when_it_was_stored(
    tasks: Tasks,
) -> None:
    task = tasks.create("Dentista", TOMORROW)
    model = FakeModel(asks_for(deletion(task)), finished("¿La borro?"), finished())
    history = MemoryHistory()
    times = iter(NOW + dt.timedelta(minutes=minute) for minute in range(4))
    chat = create_chat(model, tasks, history, now=lambda: next(times))

    asked = chat.reply("Borra el dentista")

    assert asked.awaits_deletion
    assert titles(tasks) == ["Dentista"]
    assert asked.created_at == history.recent(1)[0].created_at
    assert asked.created_at == NOW + dt.timedelta(minutes=1)
    assert not chat.reply("¿Qué tiempo hace?").awaits_deletion


@pytest.mark.parametrize(
    ("broken", "call", "changes_saved"),
    [("save", create(), True), ("between", view(), False)],
)
def test_unexpected_error_tells_if_something_may_have_changed(
    broken: str,
    call: ToolCall,
    changes_saved: bool,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    private = "dato privado"

    def fail(*_: object) -> None:
        raise RuntimeError(private)

    repository = MemoryTasks()
    setattr(repository, broken, fail)
    model = FakeModel(asks_for(call), finished())

    with pytest.raises(UnexpectedReplyError) as error:
        create_chat(model, Tasks(repository, lambda: NOW)).reply("Mañana dentista")

    assert error.value.changes_saved is changes_saved
    assert "Unexpected error: RuntimeError" in caplog.text
    assert "in fail" in caplog.text
    assert private not in caplog.text


def plan(time: str, title: str = "private") -> ToolCall:
    placed = [{"task_id": "gym", "time": time, "duration_minutes": 60}]
    arguments = {"date": "2030-01-16", "start": None, "end": None, "tasks": placed}
    return ToolCall(title, "plan_day", arguments)


SAVE_PLAN = ToolCall("save", "save_plan", {})
GYM = Task("gym", "Gimnasio", TOMORROW)


@pytest.fixture
def gym() -> MemoryTasks:
    repository = MemoryTasks()
    repository.save(GYM)
    return repository


def test_plan_is_saved_with_the_next_message_even_after_a_restart(
    gym: MemoryTasks,
) -> None:
    history = MemoryHistory()
    tasks = Tasks(gym, lambda: NOW)
    model = FakeModel(asks_for(plan("08:00")), asks_for(plan("18:00")), finished())
    reply = create_chat(model, tasks, history).reply("Organízame mañana")

    assert reply.plan is not None
    assert [entry.time for entry in reply.plan.entries] == [dt.time(18)]
    assert history.recent(1)[0].plan == reply.plan
    assert gym.get("gym") == GYM

    after_restart = FakeModel(asks_for(SAVE_PLAN), finished("Guardado"))
    saved = create_chat(after_restart, tasks, history).reply("Sí, guarda el plan")

    assert "Gimnasio" in after_restart.received[0][0].current
    assert after_restart.received[0][0].fixed == INSTRUCTIONS
    assert saved.plan is None
    assert gym.get("gym") == Task("gym", "Gimnasio", TOMORROW, dt.time(18), 60)


def test_plan_expires_if_the_next_message_does_not_confirm_it(
    gym: MemoryTasks,
) -> None:
    model = FakeModel(
        asks_for(plan("18:00")),
        finished("¿Lo guardo?"),
        finished("Hace sol"),
        asks_for(SAVE_PLAN),
        finished("¿Lo propongo otra vez?"),
    )
    chat = create_chat(model, Tasks(gym, lambda: NOW))

    for message in ("Organízame mañana", "¿Qué tiempo hace?", "Vale, guárdalo"):
        chat.reply(message)

    assert model.last_results().results[0].is_error
    assert gym.get("gym") == GYM


def test_changed_plan_needs_its_own_confirmation(gym: MemoryTasks) -> None:
    model = FakeModel(
        asks_for(plan("18:00")),
        finished(),
        asks_for(plan("19:00"), SAVE_PLAN),
        finished(),
        asks_for(SAVE_PLAN),
        finished(),
    )
    chat = create_chat(model, Tasks(gym, lambda: NOW))

    chat.reply("Organízame mañana")
    changed = chat.reply("El gimnasio más tarde")

    assert changed.plan is not None
    assert gym.get("gym") == GYM

    chat.reply("Sí, guarda el plan")
    assert gym.get("gym") == Task("gym", "Gimnasio", TOMORROW, dt.time(19), 60)


def test_failure_while_saving_a_plan_warns_and_the_answer_can_be_repeated() -> None:
    class BrokenOnce(MemoryTasks):
        broken = True

        def save_all(self, tasks: Sequence[Task]) -> None:
            if self.broken:
                self.broken = False
                raise StorageUnavailableError
            super().save_all(tasks)

    repository = BrokenOnce()
    repository.save(GYM)
    model = FakeModel(
        asks_for(plan("18:00")),
        finished(),
        asks_for(SAVE_PLAN),
        asks_for(SAVE_PLAN),
        finished(),
    )
    chat = create_chat(model, Tasks(repository, lambda: NOW))
    chat.reply("Organízame mañana")

    with pytest.raises(DataUnavailableError) as error:
        chat.reply("Sí, guarda el plan")
    assert error.value.changes_saved
    assert repository.get("gym") == GYM

    chat.reply("Sí, guarda el plan")
    assert repository.get("gym") != GYM


def test_log_does_not_contain_the_plan(
    gym: MemoryTasks, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    model = FakeModel(
        asks_for(plan("08:00"), plan("18:00")),
        finished(),
        asks_for(SAVE_PLAN),
        finished(),
    )
    chat = create_chat(model, Tasks(gym, lambda: NOW))

    chat.reply("Organízame mañana")
    chat.reply("Sí")

    assert "name=plan_day ok=False" in caplog.text
    assert "name=save_plan ok=True" in caplog.text
    for private in ("Gimnasio", "18:00", "2030-01-16", "gym"):
        assert private not in caplog.text


def change_settings(**change: str | bool) -> ToolCall:
    keep = dict.fromkeys(ChangeSettings.model_fields)
    return ToolCall("settings", "change_settings", keep | change)


ENGLISH = AssistantSettings(
    Language.ENGLISH,
    True,
    {Language.ENGLISH: Level.B1},
    Casualness.UNFILTERED,
    dt.time(21),
)


def test_settings_are_read_in_every_message_without_changing_the_fixed_block(
    tasks: Tasks,
) -> None:
    settings = MemorySettings()
    model = FakeModel(finished(), finished())
    chat = create_chat(model, tasks, settings=settings)

    chat.reply("Hola")
    settings.save(ENGLISH)
    chat.reply("Hola")

    first, second = (instructions for instructions, _ in model.received)
    assert describe_settings(AssistantSettings()) in first.current
    assert describe_settings(ENGLISH) in second.current
    assert first.fixed == second.fixed == INSTRUCTIONS


def test_model_is_not_called_if_the_settings_cannot_be_read(tasks: Tasks) -> None:
    class BrokenSettings(MemorySettings):
        def get(self) -> AssistantSettings | None:
            raise StorageUnavailableError

    model = FakeModel(finished())

    with pytest.raises(DataUnavailableError) as error:
        create_chat(model, tasks, settings=BrokenSettings()).reply("Hola")

    assert not error.value.changes_saved
    assert model.received == []


def test_changed_setting_is_kept_and_told_if_the_model_fails(tasks: Tasks) -> None:
    settings = MemorySettings()
    model = FakeModel(asks_for(change_settings(language="en")), ModelUnavailableError())

    with pytest.raises(ModelUnavailableError) as error:
        create_chat(model, tasks, settings=settings).reply("Háblame en inglés")

    assert error.value.changes_saved
    assert settings.get() == AssistantSettings(Language.ENGLISH)


def test_failure_while_saving_a_setting_tells_that_it_may_have_changed(
    tasks: Tasks,
) -> None:
    class BrokenSettings(MemorySettings):
        def save(self, settings: AssistantSettings) -> None:
            raise StorageUnavailableError

    model = FakeModel(asks_for(change_settings(language="en")))

    with pytest.raises(DataUnavailableError) as error:
        create_chat(model, tasks, settings=BrokenSettings()).reply("En inglés")

    assert error.value.changes_saved


def test_log_does_not_contain_the_settings(
    tasks: Tasks, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    change = change_settings(language="it", level="C2", casualness="unfiltered")
    model = FakeModel(asks_for(change), finished())

    create_chat(model, tasks).reply("Quiero practicar italiano")

    assert "name=change_settings ok=True" in caplog.text
    for private in ("C2", "unfiltered", "ital", "Ital"):
        assert private not in caplog.text


JAPAN = Memory("japan-id", MemoryKind.WISH, "Ir a Japón", "Por mi abuelo")
COFFEE = Memory("coffee-id", MemoryKind.TASTE, "Le encanta el café")


def remember(content: str = "Le gusta el té", **changes: Any) -> ToolCall:
    arguments: dict[str, Any] = {"kind": "taste", "content": content, "reason": None}
    arguments |= {"delicate": False, "replaces": None} | changes
    return ToolCall("remember", "save_memory", arguments)


VIEW = ToolCall("view", "view_memories", {})


def forget(number: int) -> ToolCall:
    return ToolCall("forget", "delete_memory", {"number": number})


def test_model_receives_the_memories_only_when_it_reads_them(tasks: Tasks) -> None:
    memories = MemoryMemories([JAPAN])
    model = FakeModel(finished(), asks_for(VIEW), finished("¿Y Japón?"), finished())
    chat = create_chat(model, tasks, memories=memories)

    for message in ("Hola", "No sé qué hacer", "Gracias"):
        chat.reply(message)

    assert "1 things they want to do" in model.received[0][0].current
    results = model.received[2][1][-1]
    assert isinstance(results, ToolResults)
    assert "1. Ir a Japón (reason: Por mi abuelo)" in results.results[0].content
    for instructions, conversation in (model.received[0], model.received[3]):
        assert instructions.fixed == INSTRUCTIONS
        assert "abuelo" not in f"{instructions.current}{conversation}"
    assert JAPAN.id not in f"{model.received}"


def test_model_is_not_called_if_the_memories_cannot_be_read(tasks: Tasks) -> None:
    class BrokenMemories(MemoryMemories):
        def all(self) -> list[Memory]:
            raise StorageUnavailableError

    model = FakeModel(finished())
    history = MemoryHistory()

    with pytest.raises(DataUnavailableError) as error:
        create_chat(model, tasks, history, memories=BrokenMemories()).reply("Hola")

    assert not error.value.changes_saved
    assert model.received == []
    assert history.recent(20) == []


def test_saved_memory_is_kept_and_told_if_the_model_fails(tasks: Tasks) -> None:
    memories = MemoryMemories()
    model = FakeModel(asks_for(remember()), ModelUnavailableError())

    with pytest.raises(ModelUnavailableError) as error:
        create_chat(model, tasks, memories=memories).reply("Me gusta el té")

    assert error.value.changes_saved
    assert [memory.content for memory in memories.all()] == ["Le gusta el té"]


def test_failure_while_saving_a_memory_tells_that_it_may_be_saved(
    tasks: Tasks,
) -> None:
    class BrokenMemories(MemoryMemories):
        def add(self, memory: Memory) -> None:
            raise StorageUnavailableError

    model = FakeModel(asks_for(remember()))

    with pytest.raises(DataUnavailableError) as error:
        create_chat(model, tasks, memories=BrokenMemories()).reply("Me gusta el té")

    assert error.value.changes_saved


def test_delicate_data_needs_the_next_message_even_after_a_restart(
    tasks: Tasks,
) -> None:
    memories, history = MemoryMemories(), MemoryHistory()
    allergy = remember("Es alérgico a las nueces", kind="about", delicate=True)
    model = FakeModel(asks_for(allergy), asks_for(allergy), finished("¿Lo recuerdo?"))
    create_chat(model, tasks, history, memories=memories).reply("Soy alérgico")

    assert memories.all() == []
    assert history.recent(1)[0].asks_to_remember
    assert "whether to remember" not in model.received[0][0].current

    after_restart = FakeModel(asks_for(allergy), finished("Me lo apunto"))
    create_chat(after_restart, tasks, history, memories=memories).reply("Sí")

    assert "whether to remember" in after_restart.received[0][0].current
    assert [memory.content for memory in memories.all()] == ["Es alérgico a las nueces"]
    assert not history.recent(1)[0].asks_to_remember


def test_permission_expires_after_another_topic(tasks: Tasks) -> None:
    memories = MemoryMemories()
    allergy = remember("Es alérgico a las nueces", delicate=True)
    model = FakeModel(
        asks_for(allergy),
        finished("¿Lo recuerdo?"),
        finished("Hace sol"),
        asks_for(allergy),
        finished("¿Lo recuerdo?"),
    )
    chat = create_chat(model, tasks, memories=memories)

    for message in ("Soy alérgico", "¿Qué tiempo hace?", "Sí"):
        chat.reply(message)

    assert model.last_results().results[0].is_error
    assert memories.all() == []


def test_memory_is_deleted_with_the_next_message_even_after_a_restart(
    tasks: Tasks,
) -> None:
    memories, history = MemoryMemories([COFFEE, JAPAN]), MemoryHistory()
    model = FakeModel(
        asks_for(VIEW), asks_for(forget(2), forget(2)), finished("¿Lo olvido?")
    )
    asked = create_chat(model, tasks, history, memories=memories).reply("Olvídalo")

    assert asked.awaits_deletion
    assert memories.all() == [COFFEE, JAPAN]
    assert history.recent(1)[0].deletion_requests == (JAPAN.id,)

    after_restart = FakeModel(asks_for(forget(2)), finished("Olvidado"), finished())
    chat = create_chat(after_restart, tasks, history, memories=memories)
    assert not chat.reply("Sí").awaits_deletion

    current = after_restart.received[0][0].current
    assert "Ir a Japón" in current
    assert JAPAN.id not in current
    assert memories.all() == [COFFEE]
    chat.reply("Hola")
    assert "1 tastes.\n" in after_restart.received[-1][0].current


def test_deletion_of_a_memory_expires_after_another_topic(tasks: Tasks) -> None:
    memories = MemoryMemories([JAPAN])
    model = FakeModel(
        asks_for(VIEW),
        asks_for(forget(1)),
        finished("¿Lo olvido?"),
        finished("Hace sol"),
        asks_for(VIEW),
        asks_for(forget(1)),
        finished("¿Lo olvido?"),
    )
    chat = create_chat(model, tasks, memories=memories)

    for message in ("Olvida Japón", "¿Qué tiempo hace?", "Sí"):
        chat.reply(message)

    assert memories.all() == [JAPAN]


def test_task_and_memory_are_confirmed_at_once(tasks: Tasks) -> None:
    task = tasks.create("Dentista", TOMORROW)
    memories = MemoryMemories([JAPAN])
    both = asks_for(deletion(task), forget(1))
    model = FakeModel(
        asks_for(VIEW), both, finished("¿Borro las dos?"), both, finished("Hecho")
    )
    chat = create_chat(model, tasks, memories=memories)

    chat.reply("Borra el dentista y olvida lo de Japón")
    assert (titles(tasks), memories.all()) == (["Dentista"], [JAPAN])
    chat.reply("Sí")

    current = model.received[3][0].current
    assert "these tasks: [{" in current
    assert "these memories: [{" in current
    assert (titles(tasks), memories.all()) == ([], [])


def test_log_does_not_contain_the_memories(
    tasks: Tasks, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    memories = MemoryMemories([Memory("id-privado", MemoryKind.TASTE, "gusto privado")])
    model = FakeModel(
        asks_for(VIEW),
        asks_for(
            remember("recuerdo privado"),
            remember("secreto privado", delicate=True),
            remember("x", kind="tipo privado"),
            forget(1),
        ),
        finished(),
    )

    create_chat(model, tasks, memories=memories).reply("mensaje privado")

    assert "name=view_memories ok=True" in caplog.text
    assert "name=save_memory ok=True" in caplog.text
    assert "name=save_memory ok=False" in caplog.text
    assert "name=delete_memory ok=False" in caplog.text
    assert "privado" not in caplog.text
