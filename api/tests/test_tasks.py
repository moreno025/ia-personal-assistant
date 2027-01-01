"""Test the use cases of the tasks with a fixed clock."""

import datetime as dt
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from adapters.outbound.memory_tasks import MemoryTasks
from application.tasks import TaskChanges, TaskNotFoundError, Tasks
from domain.task import InvalidTaskError, InvalidTaskReason, Task, TaskStatus

MADRID = ZoneInfo("Europe/Madrid")
TODAY = dt.date(2030, 1, 15)
YESTERDAY = TODAY - dt.timedelta(days=1)
TOMORROW = TODAY + dt.timedelta(days=1)


def create_tasks(
    now: dt.datetime = dt.datetime(2030, 1, 15, 18, 0, tzinfo=MADRID),
) -> Tasks:
    return Tasks(MemoryTasks(), now=lambda: now)


def test_created_task_is_pending_and_appears_in_the_agenda() -> None:
    tasks = create_tasks()

    task = tasks.create("Dentista", TOMORROW, dt.time(10))

    assert (task.title, task.date, task.time) == ("Dentista", TOMORROW, dt.time(10))
    assert task.status is TaskStatus.PENDING
    assert tasks.agenda(TOMORROW, TOMORROW) == [task]


def test_each_task_has_its_own_id() -> None:
    tasks = create_tasks()

    assert tasks.create("Dentista", TODAY).id != tasks.create("Compra", TODAY).id


@pytest.mark.parametrize(
    ("title", "date", "reason"),
    [
        ("Dentista", YESTERDAY, "today is 2030-01-15"),
        (" ", TODAY, "title"),
    ],
)
def test_invalid_task_is_rejected_and_not_saved(
    title: str, date: dt.date, reason: str
) -> None:
    tasks = create_tasks()

    with pytest.raises(InvalidTaskError, match=reason):
        tasks.create(title, date)

    assert tasks.agenda(YESTERDAY, TOMORROW) == []


def test_earlier_today_is_accepted() -> None:
    assert create_tasks().create("Dentista", TODAY, dt.time(10)).date == TODAY


def test_today_is_the_date_of_the_user_and_not_the_one_in_utc() -> None:
    late_in_utc = dt.datetime(2030, 6, 1, 23, 30, tzinfo=dt.UTC)
    tasks = create_tasks(now=late_in_utc.astimezone(MADRID))

    with pytest.raises(InvalidTaskError, match="today is 2030-06-02"):
        tasks.create("Dentista", dt.date(2030, 6, 1))


def test_agenda_is_ordered_by_day_and_time_with_no_time_first() -> None:
    tasks = create_tasks()
    tasks.create("Mañana", TOMORROW)
    tasks.create("Comida", TODAY, dt.time(12))
    tasks.create("Medianoche", TODAY, dt.time(0))
    tasks.create("Reunión", TODAY, dt.time(9))
    tasks.create("Sin hora", TODAY)

    titles = [task.title for task in tasks.agenda(TODAY, TOMORROW)]

    assert titles == ["Sin hora", "Medianoche", "Reunión", "Comida", "Mañana"]


def test_agenda_without_tasks_is_empty() -> None:
    assert create_tasks().agenda(TODAY, TODAY) == []


def test_agenda_accepts_31_days_but_not_32() -> None:
    tasks = create_tasks()

    assert tasks.agenda(TODAY, TODAY + dt.timedelta(days=30)) == []
    with pytest.raises(InvalidTaskError, match="31 days"):
        tasks.agenda(TODAY, TODAY + dt.timedelta(days=31))


def test_agenda_that_ends_before_it_starts_is_rejected() -> None:
    with pytest.raises(InvalidTaskError, match="ends before"):
        create_tasks().agenda(TOMORROW, TODAY)


@pytest.mark.parametrize(
    ("date", "time", "expected"),
    [
        (TOMORROW, None, (TOMORROW, dt.time(10))),
        (None, dt.time(12), (TODAY, dt.time(12))),
        (None, dt.time(0), (TODAY, dt.time(0))),
        (TOMORROW, dt.time(12), (TOMORROW, dt.time(12))),
    ],
)
def test_move_changes_only_what_is_given(
    date: dt.date | None, time: dt.time | None, expected: tuple[dt.date, dt.time]
) -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TODAY, dt.time(10), duration_minutes=30)

    moved = tasks.move(task.id, date, time)

    assert (moved.date, moved.time) == expected
    assert (moved.id, moved.title, moved.duration_minutes) == (task.id, "Dentista", 30)
    assert tasks.agenda(TODAY, TOMORROW) == [moved]


@pytest.mark.parametrize(
    ("date", "reason"), [(None, "is missing"), (YESTERDAY, "today is 2030-01-15")]
)
def test_invalid_move_is_rejected_and_changes_nothing(
    date: dt.date | None, reason: str
) -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TODAY)

    with pytest.raises(InvalidTaskError, match=reason):
        tasks.move(task.id, date)

    assert tasks.agenda(YESTERDAY, TOMORROW) == [task]


def test_new_time_does_not_leave_a_task_in_the_past() -> None:
    repository = MemoryTasks()
    overdue = Task(id="1", title="Dentista", date=YESTERDAY)
    repository.save(overdue)
    tasks = Tasks(repository, now=lambda: dt.datetime(2030, 1, 15, tzinfo=MADRID))

    with pytest.raises(InvalidTaskError, match="today is 2030-01-15"):
        tasks.move("1", time=dt.time(12))

    assert repository.get("1") == overdue


@pytest.mark.parametrize("status", ["done", "skipped"])
def test_task_that_is_not_pending_is_not_moved_or_edited(status: str) -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TODAY)
    closed = tasks.complete(task.id) if status == "done" else tasks.skip(task.id)

    with pytest.raises(InvalidTaskError, match=f"already {status}"):
        tasks.move(task.id, TOMORROW)
    with pytest.raises(InvalidTaskError, match=f"already {status}"):
        tasks.edit(task.id, {"title": "Otra"})

    assert tasks.agenda(TODAY, TOMORROW) == [closed]


def test_completed_task_stays_done_when_completed_again() -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TODAY)

    tasks.complete(task.id)
    tasks.complete(task.id)

    [found] = tasks.agenda(TODAY, TODAY)
    assert found.status is TaskStatus.DONE


class Clock:
    """A clock that only advances when it is told to."""

    def __init__(self) -> None:
        self.time = dt.datetime(2030, 1, 14, 18, 0, tzinfo=MADRID)

    def __call__(self) -> dt.datetime:
        return self.time

    def advance_a_day(self) -> dt.datetime:
        self.time += dt.timedelta(days=1)
        return self.time


@pytest.mark.parametrize("action", ["complete", "skip"])
def test_closing_twice_keeps_the_first_instant(action: str) -> None:
    clock = Clock()
    tasks = Tasks(MemoryTasks(), clock)
    task = tasks.create("Dentista", TOMORROW)
    monday = clock.time

    first = getattr(tasks, action)(task.id)
    clock.advance_a_day()

    assert first.closed_at == monday
    assert getattr(tasks, action)(task.id) == first
    assert tasks.find(task.id) == first


def test_completing_a_skipped_task_replaces_its_instant() -> None:
    clock = Clock()
    tasks = Tasks(MemoryTasks(), clock)
    task = tasks.create("Dentista", TOMORROW)
    tasks.skip(task.id)

    tuesday = clock.advance_a_day()

    assert tasks.complete(task.id).closed_at == tuesday


def test_pending_task_has_no_instant_even_after_being_closed() -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TODAY)
    assert task.closed_at is None

    tasks.complete(task.id)
    tasks.reopen(task.id)

    assert tasks.find(task.id) == task


def test_task_closed_before_keeping_the_instant_stays_without_it() -> None:
    old = Task("1", "Dentista", YESTERDAY, status=TaskStatus.DONE)
    tasks = with_stored(old)

    assert tasks.complete("1") == old
    assert tasks.find("1") == old


def test_deleted_task_does_not_exist_and_can_be_created_again() -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TOMORROW, dt.time(10))
    tasks.delete(task.id)

    for action in (tasks.find, tasks.complete, tasks.skip, tasks.reopen, tasks.delete):
        with pytest.raises(TaskNotFoundError):
            action(task.id)
    with pytest.raises(TaskNotFoundError):
        tasks.edit(task.id, {"title": "Otra"})
    again = tasks.create("Dentista", TOMORROW, dt.time(10))

    assert tasks.agenda(TODAY, TOMORROW) == [again]


def test_unknown_task_is_not_moved_or_completed() -> None:
    tasks = create_tasks()

    with pytest.raises(TaskNotFoundError):
        tasks.move("unknown", TOMORROW)
    with pytest.raises(TaskNotFoundError):
        tasks.complete("unknown")
    with pytest.raises(TaskNotFoundError):
        tasks.delete("unknown")
    with pytest.raises(TaskNotFoundError):
        tasks.skip("unknown")
    with pytest.raises(TaskNotFoundError):
        tasks.reopen("unknown")
    with pytest.raises(TaskNotFoundError):
        tasks.edit("unknown", {"title": "Otra"})


@pytest.mark.parametrize("done", [False, True])
def test_deletes_only_that_task_pending_or_done(done: bool) -> None:
    tasks = create_tasks()
    dentist = tasks.create("Dentista", TODAY)
    other = tasks.create("Compra", TODAY)
    if done:
        dentist = tasks.complete(dentist.id)

    assert tasks.delete(dentist.id) == dentist

    assert tasks.agenda(TODAY, TODAY) == [other]


@pytest.mark.parametrize(
    ("week", "change", "expected"),
    [
        (False, {"date": dt.date(2030, 1, 18)}, 1),
        (False, {"date": TODAY}, 0),
        (False, {"time": dt.time(12)}, 0),
        (False, {"date": dt.date(2030, 1, 16), "time": dt.time(12)}, 0),
        (False, {"whole_week": True}, 1),
        (True, {"date": dt.date(2030, 1, 18)}, 0),
        (True, {"date": dt.date(2030, 1, 20)}, 0),
        (True, {"date": dt.date(2030, 1, 21), "whole_week": True}, 1),
    ],
)
def test_only_a_later_last_day_counts_as_postponed(
    week: bool, change: dict[str, Any], expected: int
) -> None:
    tasks = create_tasks()
    task = tasks.create("Gestión", TOMORROW, whole_week=week)

    assert tasks.move(task.id, **change).times_postponed == expected


def test_postponements_add_up_and_completing_keeps_them() -> None:
    tasks = create_tasks()
    task = tasks.create("Gestión", TODAY)

    tasks.move(task.id, TOMORROW)
    tasks.move(task.id, TODAY)
    tasks.move(task.id, TOMORROW)

    assert tasks.complete(task.id).times_postponed == 2


@pytest.mark.parametrize("time", [None, dt.time(10)])
def test_identical_pending_task_is_rejected(time: dt.time | None) -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TODAY, time)

    with pytest.raises(InvalidTaskError, match="already exists"):
        tasks.create(" dentista ", TODAY, time)

    assert tasks.agenda(TODAY, TODAY) == [task]


def test_same_title_is_accepted_at_another_time_or_day_or_when_done() -> None:
    tasks = create_tasks()
    morning = tasks.create("Paseo", TODAY, dt.time(9))

    tasks.create("Paseo", TODAY, dt.time(20))
    tasks.create("Paseo", TOMORROW, dt.time(9))
    tasks.complete(morning.id)
    tasks.create("Paseo", TODAY, dt.time(9))

    assert len(tasks.agenda(TODAY, TOMORROW)) == 4


MONDAY = dt.date(2030, 1, 14)
SUNDAY = dt.date(2030, 1, 20)


def test_task_without_a_day_is_for_the_current_week() -> None:
    task = create_tasks().create("Comprar leche", None)

    assert task.whole_week
    assert (task.date, task.last_day) == (MONDAY, SUNDAY)


def test_time_without_a_day_is_rejected_and_not_saved() -> None:
    tasks = create_tasks()

    with pytest.raises(InvalidTaskError, match="day is missing"):
        tasks.create("Dentista", None, dt.time(10))

    assert tasks.agenda(MONDAY, SUNDAY) == []


def test_current_week_is_accepted_until_sunday_but_not_a_previous_one() -> None:
    sunday_night = dt.datetime(2030, 1, 20, 23, 0, tzinfo=MADRID)
    tasks = create_tasks(now=sunday_night)

    assert tasks.create("Comprar leche", None).date == MONDAY
    with pytest.raises(InvalidTaskError, match="today is 2030-01-20"):
        tasks.create("Compra", MONDAY - dt.timedelta(days=1), whole_week=True)


def test_agenda_puts_the_tasks_of_the_week_at_the_end() -> None:
    tasks = create_tasks()
    week = tasks.create("Comprar leche", None)
    day = tasks.create("Dentista", TOMORROW, dt.time(10))

    assert tasks.agenda(TOMORROW, TOMORROW) == [day, week]
    assert tasks.agenda(SUNDAY, SUNDAY) == [week]
    assert tasks.agenda(SUNDAY + dt.timedelta(days=1), dt.date(2030, 1, 31)) == []


def test_move_from_the_week_to_a_day_and_back() -> None:
    tasks = create_tasks()
    task = tasks.create("Comprar leche", None)

    day = tasks.move(task.id, TOMORROW, dt.time(12))
    assert (day.whole_week, day.date, day.time) == (False, TOMORROW, dt.time(12))

    week = tasks.move(task.id, whole_week=True)
    assert (week.whole_week, week.date, week.time) == (True, MONDAY, None)


def test_task_of_the_week_does_not_accept_only_a_time() -> None:
    tasks = create_tasks()
    task = tasks.create("Comprar leche", None)

    with pytest.raises(InvalidTaskError, match="day is missing"):
        tasks.move(task.id, time=dt.time(12))

    assert tasks.agenda(MONDAY, SUNDAY) == [task]


def test_identical_task_of_the_week_is_rejected() -> None:
    tasks = create_tasks()
    tasks.create("Comprar leche", None)

    with pytest.raises(InvalidTaskError, match="already exists"):
        tasks.create("comprar leche", None)

    assert tasks.create("Comprar leche", MONDAY + dt.timedelta(days=1))


def with_stored(*stored: Task) -> Tasks:
    """Return the use cases with tasks that could not be created today."""
    repository = MemoryTasks()
    for task in stored:
        repository.save(task)
    return Tasks(repository, lambda: dt.datetime(2030, 1, 15, 18, tzinfo=MADRID))


LAST_WEEK = dt.date(2030, 1, 7)
OVERDUE = Task("1", "Dentista", YESTERDAY, dt.time(10), 30)


def test_overdue_tasks_go_from_the_oldest_to_the_newest() -> None:
    late = Task("2", "Tarde", dt.date(2030, 1, 10), dt.time(20))
    early = Task("3", "Pronto", dt.date(2030, 1, 10), dt.time(9))
    week = Task("4", "Semana", LAST_WEEK, whole_week=True)
    last_year = Task("5", "Antigua", dt.date(2029, 1, 10))
    tasks = with_stored(OVERDUE, week, late, early, last_year)
    tasks.create("Hoy", TODAY, dt.time(10))
    tasks.create("Esta semana", None)

    assert tasks.overdue() == [last_year, early, late, week, OVERDUE]


def test_overview_has_today_its_tasks_and_the_overdue_ones() -> None:
    tasks = with_stored(OVERDUE)
    today = tasks.create("Hoy", TODAY)
    tomorrow = tasks.create("Mañana", TOMORROW)

    overview = tasks.overview()
    assert (overview.today, overview.tasks, overview.overdue) == (
        TODAY,
        [today],
        [OVERDUE],
    )
    assert tasks.overview(TOMORROW, TOMORROW).tasks == [tomorrow]


def test_skipped_task_is_not_overdue_but_stays_in_its_day() -> None:
    tasks = with_stored(OVERDUE)

    skipped = tasks.skip(OVERDUE.id)

    assert skipped.status is TaskStatus.SKIPPED
    assert tasks.skip(OVERDUE.id) == skipped
    assert tasks.overdue() == []
    assert tasks.agenda(YESTERDAY, YESTERDAY) == [skipped]


def test_done_task_is_not_skipped_but_a_skipped_one_can_be_completed() -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TODAY)
    tasks.skip(task.id)

    assert tasks.complete(task.id).status is TaskStatus.DONE
    with pytest.raises(InvalidTaskError, match="already done"):
        tasks.skip(task.id)
    assert tasks.find(task.id).status is TaskStatus.DONE


def test_reopened_task_is_pending_with_the_same_content() -> None:
    tasks = with_stored(OVERDUE)

    tasks.complete(OVERDUE.id)
    assert tasks.reopen(OVERDUE.id) == OVERDUE
    tasks.skip(OVERDUE.id)
    assert tasks.reopen(OVERDUE.id) == OVERDUE
    assert tasks.reopen(OVERDUE.id) == OVERDUE
    assert tasks.overdue() == [OVERDUE]


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"title": " Médico "}, ("Médico", TODAY, dt.time(10), 30)),
        ({"time": None}, ("Dentista", TODAY, None, 30)),
        ({"duration_minutes": None}, ("Dentista", TODAY, dt.time(10), None)),
        (
            {"date": TOMORROW, "time": dt.time(0), "duration_minutes": 5},
            ("Dentista", TOMORROW, dt.time(0), 5),
        ),
    ],
)
def test_edit_changes_what_is_given_and_removes_what_is_none(
    changes: TaskChanges, expected: tuple[object, ...]
) -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TODAY, dt.time(10), duration_minutes=30)

    edited = tasks.edit(task.id, changes)

    assert (
        edited.title,
        edited.date,
        edited.time,
        edited.duration_minutes,
    ) == expected
    assert tasks.agenda(TODAY, TOMORROW) == [edited]


def test_edit_from_a_day_to_the_week_and_back() -> None:
    tasks = create_tasks()
    task = tasks.create("Compra", TODAY, dt.time(10))

    week = tasks.edit(task.id, {"whole_week": True})
    assert (week.whole_week, week.date, week.time) == (True, MONDAY, None)
    with pytest.raises(InvalidTaskError, match="day is missing"):
        tasks.edit(task.id, {"time": dt.time(10)})
    with pytest.raises(InvalidTaskError, match="day is missing"):
        tasks.edit(task.id, {"whole_week": False})

    day = tasks.edit(task.id, {"date": TOMORROW, "time": dt.time(12)})
    assert (day.whole_week, day.date, day.time) == (False, TOMORROW, dt.time(12))


def test_content_of_an_overdue_task_can_be_edited_without_moving_it() -> None:
    tasks = with_stored(OVERDUE)

    edited = tasks.edit(OVERDUE.id, {"title": "Médico", "date": YESTERDAY})

    assert (edited.title, edited.date) == ("Médico", YESTERDAY)


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({}, InvalidTaskReason.NO_CHANGES),
        ({"title": " "}, InvalidTaskReason.INVALID_TITLE),
        ({"duration_minutes": 0}, InvalidTaskReason.INVALID_DURATION),
        ({"date": YESTERDAY}, InvalidTaskReason.PAST_DATE),
        ({"date": LAST_WEEK, "whole_week": True}, InvalidTaskReason.PAST_DATE),
    ],
)
def test_invalid_edit_is_rejected_and_changes_nothing(
    changes: TaskChanges, reason: InvalidTaskReason
) -> None:
    tasks = create_tasks()
    task = tasks.create("Dentista", TODAY)

    with pytest.raises(InvalidTaskError) as error:
        tasks.edit(task.id, changes)

    assert error.value.reason is reason
    assert tasks.find(task.id) == task


def test_only_an_edit_with_a_later_day_counts_as_postponed() -> None:
    tasks = create_tasks()
    task = tasks.create("Gestión", TODAY)

    assert tasks.edit(task.id, {"title": "Banco"}).times_postponed == 0
    assert tasks.edit(task.id, {"date": TOMORROW}).times_postponed == 1
    assert tasks.edit(task.id, {"date": TODAY}).times_postponed == 1
