"""Test the tool that changes the settings, as the model uses it."""

import datetime as dt
import json
from dataclasses import replace
from typing import Any

import pytest

from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_tasks import MemoryTasks
from application.memories import Memories
from application.model import ToolCall, ToolResult
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.settings_text import describe_settings
from application.tasks import Tasks
from application.tools import AssistantTools
from domain.settings import AssistantSettings, Casualness, Language, Level

NOW = dt.datetime(2030, 1, 15, 18, 0, tzinfo=dt.UTC)
KEEP = {
    "language": None,
    "practice": None,
    "level": None,
    "casualness": None,
    "review_time": None,
}
ENGLISH = AssistantSettings(Language.ENGLISH, True, {Language.ENGLISH: Level.B2})


def run(repository: MemorySettings, **change: Any) -> ToolResult:
    tasks = Tasks(MemoryTasks(), now=lambda: NOW)
    session = AssistantTools(
        tasks,
        Preferences(repository),
        ReviewReasons(MemoryReviews(), lambda: NOW),
        Memories(MemoryMemories(), lambda: NOW),
    ).start()
    return session.run(ToolCall("call_1", "change_settings", KEEP | change))


def test_language_practice_and_level_are_saved_together() -> None:
    repository = MemorySettings()

    result = run(repository, language="en", practice=True, level="B1")

    saved = AssistantSettings(Language.ENGLISH, True, {Language.ENGLISH: Level.B1})
    assert (result.is_error, result.data_changed) == (False, True)
    assert repository.get() == saved
    content = json.loads(result.content)
    assert describe_settings(saved) in content["current_settings"]
    assert "next" not in content


def test_null_keeps_the_value() -> None:
    repository = MemorySettings(ENGLISH)

    run(repository, casualness="formal")

    assert repository.get() == AssistantSettings(
        Language.ENGLISH, True, {Language.ENGLISH: Level.B2}, Casualness.FORMAL
    )


def test_time_of_the_review_changes_alone_and_the_result_confirms_it() -> None:
    repository = MemorySettings(ENGLISH)

    result = run(repository, review_time="21:30")

    assert repository.get() == replace(ENGLISH, review_time=dt.time(21, 30))
    assert "every day at 21:30" in json.loads(result.content)["current_settings"]


@pytest.mark.parametrize(
    ("change", "asks"),
    [
        ({"language": "fr"}, True),
        ({"language": "fr", "level": "A1"}, False),
        ({"language": "fr", "practice": False}, False),
        ({"language": "es"}, False),
        ({"language": "en"}, False),
    ],
)
def test_level_is_asked_only_if_it_is_needed(
    change: dict[str, Any], asks: bool
) -> None:
    content = json.loads(run(MemorySettings(ENGLISH), **change).content)

    assert ("next" in content) is asks


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"level": "B1"}, "Spanish has no level"),
        ({"language": "de"}, "language: "),
        ({"language": "en", "level": "B3"}, "level: "),
        ({"casualness": "rude"}, "casualness: "),
        ({"theme": "snow"}, "theme: "),
        ({"review_time": "00:00"}, "from 18:00 to 23:00"),
        ({"review_time": "21:10"}, "from 18:00 to 23:00"),
        ({"review_time": "9 pm"}, "review_time: "),
    ],
)
def test_error_explains_the_reason_and_changes_nothing(
    change: dict[str, Any], reason: str
) -> None:
    repository = MemorySettings()

    result = run(repository, **change)

    assert (result.is_error, result.data_changed) == (True, False)
    assert reason in result.content
    assert repository.get() is None
