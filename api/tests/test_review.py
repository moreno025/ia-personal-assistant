"""Test when the review of a day is due and what it contains."""

import datetime as dt
from dataclasses import replace
from zoneinfo import ZoneInfo

import pytest

from adapters.outbound.memory_tasks import MemoryTasks
from application.tasks import Tasks
from domain.review import Review, ReviewedTask, is_due, review_day
from domain.task import Task, TaskStatus

MADRID = ZoneInfo("Europe/Madrid")
HALF_PAST_TEN = dt.time(22, 30)
WEDNESDAY = dt.date(2030, 1, 16)
SUNDAY = dt.date(2030, 1, 20)


@pytest.mark.parametrize(
    ("hour", "minute", "due"),
    [(22, 29, False), (22, 30, True), (22, 45, True), (23, 59, True), (0, 5, False)],
)
def test_review_is_due_from_its_time_until_midnight(
    hour: int, minute: int, due: bool
) -> None:
    now = dt.datetime(2030, 1, 16, hour, minute, tzinfo=MADRID)

    assert is_due(now, HALF_PAST_TEN) is due


@pytest.mark.parametrize(
    ("day", "due_in_utc"),
    [
        (dt.date(2030, 3, 30), dt.time(21, 30)),
        (dt.date(2030, 3, 31), dt.time(20, 30)),
        (dt.date(2030, 10, 26), dt.time(20, 30)),
        (dt.date(2030, 10, 27), dt.time(21, 30)),
    ],
)
def test_review_follows_the_clock_of_the_user_when_it_changes(
    day: dt.date, due_in_utc: dt.time
) -> None:
    instant = dt.datetime.combine(day, due_in_utc, dt.UTC)
    before = instant - dt.timedelta(minutes=1)

    assert is_due(instant.astimezone(MADRID), HALF_PAST_TEN)
    assert not is_due(before.astimezone(MADRID), HALF_PAST_TEN)


def review(day: dt.date, *stored: Task) -> Review:
    """Review a day at 22:30 with the tasks that were stored."""
    repository = MemoryTasks()
    repository.save_all(stored)
    now = dt.datetime.combine(day, HALF_PAST_TEN, MADRID)
    tasks = Tasks(repository, lambda: now)
    return review_day(
        day, tasks.completed_on(day), tasks.agenda(day, day), tasks.overdue_on(day)
    )


def photograph(task: Task) -> tuple[ReviewedTask, ...]:
    return (ReviewedTask(task.id, task.title, task.last_day),)


def done_at(task: Task, *instant: int) -> Task:
    closed_at = dt.datetime(*instant, tzinfo=MADRID)  # type: ignore[arg-type, misc]
    return replace(task, status=TaskStatus.DONE, closed_at=closed_at)


TODAY = Task("today", "Banco", WEDNESDAY)
LATE = Task("late", "Informe", dt.date(2030, 1, 14))


def test_pending_task_of_today_and_overdue_one_are_told_apart() -> None:
    tomorrow = Task("tomorrow", "Compra", dt.date(2030, 1, 17))

    found = review(WEDNESDAY, TODAY, LATE, tomorrow)

    assert found == Review(
        WEDNESDAY, pending=photograph(TODAY), overdue=photograph(LATE)
    )
    assert found.undone == photograph(TODAY) + photograph(LATE)
    assert not found.is_empty


def test_overdue_task_completed_today_is_done_and_nothing_else() -> None:
    done = done_at(LATE, 2030, 1, 16, 10)

    assert review(WEDNESDAY, done) == Review(WEDNESDAY, done=photograph(LATE))


def test_task_of_the_week_waits_until_sunday() -> None:
    week = Task("week", "Leche", WEDNESDAY, whole_week=True)

    assert review(WEDNESDAY, week).is_empty
    assert review(SUNDAY, week).pending == (ReviewedTask("week", "Leche", SUNDAY),)


def test_day_goes_from_midnight_to_midnight_in_madrid() -> None:
    repository = [
        done_at(replace(TODAY, id="before"), 2030, 1, 15, 23, 59),
        done_at(replace(TODAY, id="first"), 2030, 1, 16, 0, 0),
        done_at(replace(TODAY, id="last"), 2030, 1, 16, 23, 59),
        done_at(replace(TODAY, id="after"), 2030, 1, 17, 0, 0),
    ]

    found = review(WEDNESDAY, *repository)

    assert [task.task_id for task in found.done] == ["first", "last"]


def test_skipped_task_and_one_without_its_instant_are_not_in_the_review() -> None:
    skipped = replace(
        TODAY,
        status=TaskStatus.SKIPPED,
        closed_at=dt.datetime(2030, 1, 16, 10, tzinfo=MADRID),
    )
    unknown = replace(LATE, status=TaskStatus.DONE)

    assert review(WEDNESDAY, skipped, unknown).is_empty
