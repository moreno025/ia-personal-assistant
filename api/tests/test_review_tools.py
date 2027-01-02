"""Test the tool that completes the last review, as the model uses it."""

import datetime as dt
import json
import logging
from dataclasses import replace

import pytest

from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_tasks import MemoryTasks
from application.memories import Memories
from application.model import ToolCall, ToolResult
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.tasks import Tasks
from application.tools import AssistantTools
from domain.review import Review, ReviewedTask

NOW = dt.datetime(2030, 1, 15, 9, 0, tzinfo=dt.UTC)
YESTERDAY = dt.date(2030, 1, 14)
REVIEW = Review(YESTERDAY, pending=(ReviewedTask("bank", "Banco", YESTERDAY),))


def run(reviews: MemoryReviews, reason: object) -> ToolResult:
    tools = AssistantTools(
        Tasks(MemoryTasks(), lambda: NOW),
        Preferences(MemorySettings()),
        ReviewReasons(reviews, lambda: NOW),
        Memories(MemoryMemories(), lambda: NOW),
    )
    return tools.start().run(
        ToolCall("call_1", "save_review_reasons", {"reason": reason})
    )


def stored(*reviews: Review) -> MemoryReviews:
    repository = MemoryReviews()
    for review in reviews:
        repository.save(review)
    return repository


@pytest.mark.parametrize("day", [YESTERDAY, NOW.date()])
def test_reason_is_added_to_the_review_of_today_or_yesterday(day: dt.date) -> None:
    review = replace(REVIEW, date=day)
    reviews = stored(review)

    result = run(reviews, " Estaba malo ")

    assert (result.is_error, result.data_changed) == (False, True)
    assert json.loads(result.content)["review_of"].endswith(day.isoformat())
    assert reviews.last() == replace(review, reasons="Estaba malo")


def test_another_reason_is_added_to_the_previous_one() -> None:
    reviews = stored(REVIEW)

    run(reviews, "Estaba malo")
    run(reviews, "Y salí tarde")

    assert reviews.last() == replace(REVIEW, reasons="Estaba malo\nY salí tarde")


def test_longest_reason_is_accepted() -> None:
    assert not run(stored(REVIEW), "a" * 500).is_error


@pytest.mark.parametrize(
    ("day", "reason", "explanation"),
    [
        (YESTERDAY, " ", "between 1 and 500"),
        (YESTERDAY, "a" * 501, "between 1 and 500"),
        (YESTERDAY, None, "reason: "),
        (dt.date(2030, 1, 13), "Estaba malo", "last review is of 2030-01-13"),
    ],
)
def test_error_explains_the_reason_and_changes_nothing(
    day: dt.date, reason: str | None, explanation: str
) -> None:
    review = replace(REVIEW, date=day)
    reviews = stored(review)

    result = run(reviews, reason)

    assert (result.is_error, result.data_changed) == (True, False)
    assert explanation in result.content
    assert reviews.last() == review


def test_without_reviews_the_reason_is_rejected() -> None:
    result = run(stored(), "Estaba malo")

    assert result.is_error
    assert "no nightly review" in result.content


def test_log_does_not_contain_the_reason(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)

    run(stored(REVIEW), "motivo privado")
    run(stored(), "motivo privado")

    assert "privado" not in caplog.text
