"""Test the nightly review with a fake model and everything else in memory."""

import datetime as dt
import logging
from collections.abc import Callable, Sequence
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_tasks import MemoryTasks
from application.history import StoredMessage
from application.model import (
    AssistantMessage,
    ConversationItem,
    Instructions,
    ModelReply,
    ModelUnavailableError,
    ToolDefinition,
    UserMessage,
)
from application.nightly_review import NightlyReview, UnfinishedMessageError
from application.notifications import NotificationNotSentError
from application.settings import Preferences
from application.settings_text import CORRECTIONS_HEADING
from application.storage import StorageUnavailableError
from application.tasks import Tasks
from domain.review import Review
from domain.settings import AssistantSettings, Language, Level
from domain.task import Task

MADRID = ZoneInfo("Europe/Madrid")
TODAY = dt.date(2030, 1, 16)
NIGHT = dt.datetime(2030, 1, 16, 22, 31, tzinfo=MADRID)
NOTE = UserMessage(
    "[Wednesday 2030-01-16 22:31] (Nightly review. The user has not written anything.)"
)
MESSAGE = ModelReply("¿Qué hacemos con el banco?", "finished", 900, 60)
BANK = Task("bank", "Banco", TODAY)
REPORT = Task("report", "Informe", dt.date(2030, 1, 14))


class FakeModel:
    """Return the given replies in order and remember what it received."""

    def __init__(self, *replies: ModelReply | Exception) -> None:
        self.received: list[tuple[Instructions, list[ConversationItem]]] = []
        self._replies = list(replies)

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        assert tools == []
        self.received.append((instructions, list(conversation)))
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class World:
    """Everything that a review reads and writes."""

    def __init__(
        self,
        *replies: ModelReply | Exception,
        settings: AssistantSettings | None = None,
    ) -> None:
        self.model = FakeModel(*replies)
        self.repository = MemoryTasks()
        self.tasks = Tasks(self.repository, lambda: NIGHT)
        self.settings = MemorySettings(settings)
        self.reviews = MemoryReviews()
        self.history = MemoryHistory()
        self.notified: list[dt.date] = []

    def notify(self, day: dt.date) -> None:
        assert self.history.has_review(day)
        self.notified.append(day)

    def run(self, now: dt.datetime = NIGHT) -> None:
        NightlyReview(
            self.model,
            self.tasks,
            Preferences(self.settings),
            self.reviews,
            self.history,
            self.notify,
        ).run(now)


def test_review_and_its_message_are_stored_without_changing_the_tasks() -> None:
    world = World(MESSAGE)
    world.repository.save_all([BANK, REPORT])

    world.run()

    review = world.reviews.get(TODAY)
    assert review is not None
    assert [task.title for task in review.undone] == ["Banco", "Informe"]
    assert world.history.recent(20) == [
        StoredMessage("assistant", MESSAGE.text, NIGHT, 900, 60, review_date=TODAY)
    ]
    [(instructions, conversation)] = world.model.received
    assert '"not_done_today": ["Banco"]' in instructions.current
    assert '"title": "Informe", "last_day": "Monday 2030-01-14"' in instructions.current
    assert conversation == [NOTE]
    assert [world.repository.get(task.id) for task in (BANK, REPORT)] == [BANK, REPORT]


def test_nothing_happens_before_the_time_or_after_midnight() -> None:
    world = World()
    world.repository.save(BANK)

    world.run(dt.datetime(2030, 1, 16, 22, 15, tzinfo=MADRID))
    world.run(dt.datetime(2030, 1, 17, 0, 5, tzinfo=MADRID))

    assert world.reviews.last() is None
    assert world.history.recent(20) == []
    assert world.notified == []


def test_empty_day_is_saved_without_a_message() -> None:
    world = World()

    world.run()
    world.run()

    assert world.reviews.get(TODAY) == Review(TODAY)
    assert world.model.received == []
    assert world.history.recent(20) == []
    assert world.notified == []


def test_day_with_everything_done_has_a_message() -> None:
    world = World(MESSAGE)
    world.repository.save(BANK)
    world.tasks.complete(BANK.id)

    world.run()

    current = world.model.received[0][0].current
    assert '"done": {"total": 1, "titles": ["Banco"]}' in current
    assert '"not_done_today": [], "overdue": [], "more_not_done": 0' in current


def test_repeated_run_changes_nothing_even_with_a_later_time() -> None:
    world = World(MESSAGE)
    world.repository.save(BANK)
    world.run()
    saved = world.reviews.get(TODAY)
    world.tasks.complete(BANK.id)
    world.settings.save(AssistantSettings(review_time=dt.time(23)))

    world.run(NIGHT + dt.timedelta(minutes=30))

    assert world.reviews.get(TODAY) == saved
    assert len(world.history.recent(20)) == 1
    assert len(world.model.received) == 1


@pytest.mark.parametrize(
    ("failure", "error"),
    [
        (ModelUnavailableError(), ModelUnavailableError),
        (ModelReply("A medias", "incomplete", 1, 1), UnfinishedMessageError),
        (ModelReply(" ", "finished", 1, 1), UnfinishedMessageError),
    ],
)
def test_message_that_fails_is_written_later_from_what_was_saved(
    failure: ModelReply | Exception, error: type[Exception]
) -> None:
    world = World(failure, MESSAGE)
    world.repository.save(BANK)
    with pytest.raises(error):
        world.run()
    assert world.history.recent(20) == []
    assert world.notified == []
    world.tasks.complete(BANK.id)

    world.run(NIGHT + dt.timedelta(minutes=15))

    assert [message.text for message in world.history.recent(20)] == [MESSAGE.text]
    assert '"not_done_today": ["Banco"]' in world.model.received[1][0].current


def test_database_that_fails_is_tried_again() -> None:
    class StoppedTasks(MemoryTasks):
        stopped = True

        def between(self, start: dt.date, end: dt.date) -> list[Task]:
            if self.stopped:
                raise StorageUnavailableError
            return super().between(start, end)

    world = World(MESSAGE)
    world.repository = StoppedTasks()
    world.tasks = Tasks(world.repository, lambda: NIGHT)
    world.repository.save(BANK)
    with pytest.raises(StorageUnavailableError):
        world.run()
    assert world.reviews.last() is None

    world.repository.stopped = False
    world.run(NIGHT + dt.timedelta(minutes=15))

    assert world.reviews.get(TODAY) is not None
    assert len(world.history.recent(20)) == 1


def test_only_ten_undone_tasks_are_named_and_the_rest_are_counted() -> None:
    world = World(MESSAGE)
    world.repository.save_all(
        [Task(f"t{n}", f"Hoy {n:02}", TODAY) for n in range(8)]
        + [Task(f"o{n}", f"Tarde {n:02}", REPORT.date) for n in range(17)]
    )

    world.run()

    current = world.model.received[0][0].current
    assert (current.count("Hoy "), current.count("Tarde ")) == (8, 2)
    assert '"more_not_done": 15' in current
    review = world.reviews.get(TODAY)
    assert review is not None and len(review.undone) == 25


def test_practice_mode_has_its_language_and_level_without_corrections() -> None:
    english = AssistantSettings(Language.ENGLISH, True, {Language.ENGLISH: Level.B1})
    world = World(MESSAGE, settings=english)
    world.repository.save(BANK)

    world.run()

    instructions = world.model.received[0][0]
    assert "Write the whole reply in English" in instructions.current
    assert "level B1" in instructions.current
    assert CORRECTIONS_HEADING not in instructions.fixed + instructions.current


def test_model_receives_only_the_messages_of_today() -> None:
    def message(role: Any, text: str, *instant: int) -> StoredMessage:
        return StoredMessage(role, text, dt.datetime(2030, 1, *instant, tzinfo=MADRID))  # type: ignore[arg-type, misc]

    world = World(MESSAGE)
    world.repository.save(BANK)
    world.history.add(
        message("user", "De ayer", 15, 23, 50), message("assistant", "Tarde", 16, 0, 1)
    )
    world.history.add(
        message("user", "Mi madre está en el hospital", 16, 17),
        message("assistant", "Lo siento mucho", 16, 17),
    )

    world.run()

    assert world.model.received[0][1] == [
        UserMessage("[Wednesday 2030-01-16 17:00] Mi madre está en el hospital"),
        AssistantMessage("Lo siento mucho"),
        NOTE,
    ]


def test_every_run_notifies_when_the_message_exists() -> None:
    world = World(MESSAGE)
    world.repository.save(BANK)

    world.run()
    world.run(NIGHT + dt.timedelta(minutes=15))

    assert world.notified == [TODAY, TODAY]


def test_notification_that_fails_keeps_the_review_and_fails_the_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(day: dt.date) -> None:
        raise NotificationNotSentError

    world = World(MESSAGE)
    world.repository.save(BANK)
    monkeypatch.setattr(world, "notify", fail)

    with pytest.raises(NotificationNotSentError):
        world.run()

    assert world.reviews.get(TODAY) is not None
    assert [message.text for message in world.history.recent(20)] == [MESSAGE.text]


def test_log_says_what_was_done_without_anything_private(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    world = World(MESSAGE)
    world.repository.save(BANK)

    world.run()
    world.run()

    for step in ("saved", "message stored", "already done"):
        assert f"Nightly review: {step}" in caplog.text
    for private in ("Banco", "banco", "bank"):
        assert private not in caplog.text
