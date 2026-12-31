"""Test the rules that every task follows."""

import datetime as dt
from typing import Any

import pytest

from domain.task import InvalidTaskError, InvalidTaskReason, Task, TaskStatus

DAY = dt.date(2030, 1, 15)


def test_new_task_is_pending_and_only_needs_title_and_date() -> None:
    task = Task(id="1", title="Dentista", date=DAY)

    assert task.status is TaskStatus.PENDING
    assert task.time is None
    assert task.duration_minutes is None


@pytest.mark.parametrize("title", ["a", "a" * 200, f" {'a' * 200}\n"])
def test_title_is_accepted_without_the_spaces_around_it(title: str) -> None:
    assert Task(id="1", title=title, date=DAY).title == title.strip()


@pytest.mark.parametrize("title", ["", " \n", "a" * 201])
def test_title_outside_the_limits_is_rejected(title: str) -> None:
    with pytest.raises(InvalidTaskError, match="title"):
        Task(id="1", title=title, date=DAY)


@pytest.mark.parametrize("minutes", [1, 1440])
def test_duration_within_the_limits_is_accepted(minutes: int) -> None:
    task = Task(id="1", title="Dentista", date=DAY, duration_minutes=minutes)

    assert task.duration_minutes == minutes


@pytest.mark.parametrize("minutes", [-1, 0, 1441])
def test_duration_outside_the_limits_is_rejected(minutes: int) -> None:
    with pytest.raises(InvalidTaskError, match="duration"):
        Task(id="1", title="Dentista", date=DAY, duration_minutes=minutes)


@pytest.mark.parametrize("day", [14, 17, 20])
def test_week_goes_from_monday_to_sunday(day: int) -> None:
    task = Task(id="1", title="Compra", date=dt.date(2030, 1, day), whole_week=True)

    assert (task.date, task.last_day) == (dt.date(2030, 1, 14), dt.date(2030, 1, 20))


def test_task_for_a_day_ends_that_day() -> None:
    assert Task(id="1", title="Dentista", date=DAY).last_day == DAY


def test_week_with_a_time_is_rejected() -> None:
    with pytest.raises(InvalidTaskError, match="day is missing"):
        Task(id="1", title="Compra", date=DAY, time=dt.time(10), whole_week=True)


@pytest.mark.parametrize(
    ("whole_week", "today", "overdue"),
    [
        (False, DAY, False),
        (False, dt.date(2030, 1, 16), True),
        (True, dt.date(2030, 1, 20), False),
        (True, dt.date(2030, 1, 21), True),
    ],
)
def test_pending_task_is_overdue_the_day_after_its_last_one(
    whole_week: bool, today: dt.date, overdue: bool
) -> None:
    task = Task(id="1", title="Compra", date=DAY, whole_week=whole_week)

    assert task.is_overdue(today) is overdue


@pytest.mark.parametrize("status", [TaskStatus.DONE, TaskStatus.SKIPPED])
def test_task_that_is_not_pending_is_never_overdue(status: TaskStatus) -> None:
    task = Task(id="1", title="Compra", date=DAY, status=status)

    assert not task.is_overdue(dt.date(2030, 2, 1))


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        ({"title": ""}, InvalidTaskReason.INVALID_TITLE),
        ({"duration_minutes": 0}, InvalidTaskReason.INVALID_DURATION),
        (
            {"time": dt.time(10), "whole_week": True},
            InvalidTaskReason.MISSING_DAY,
        ),
    ],
)
def test_rejection_has_its_reason(
    content: dict[str, Any], reason: InvalidTaskReason
) -> None:
    valid: dict[str, Any] = {"id": "1", "title": "Compra", "date": DAY}

    with pytest.raises(InvalidTaskError) as error:
        Task(**valid | content)

    assert error.value.reason is reason
