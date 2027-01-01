"""Test that every place that stores tasks behaves in the same way."""

import datetime as dt
from collections.abc import Callable
from dataclasses import replace
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest
from postgrest import SyncPostgrestClient

from adapters.outbound.memory_tasks import MemoryTasks
from adapters.outbound.supabase_tasks import SupabaseTasks
from application.storage import StorageUnavailableError
from application.tasks import TaskRepository
from domain.task import Task, TaskStatus


def task_id(number: int) -> str:
    return f"10000000-0000-4000-8000-{number:012}"


MONDAY = Task(id=task_id(1), title="Dentista", date=dt.date(2030, 1, 14))
TUESDAY = Task(id=task_id(2), title="Gimnasio", date=dt.date(2030, 1, 15))
WEDNESDAY = Task(id=task_id(3), title="Compra", date=dt.date(2030, 1, 16))
NOON = dt.datetime(2030, 1, 14, 12, 0, tzinfo=ZoneInfo("Europe/Madrid"))
WEEK = Task(id=task_id(4), title="Leche", date=MONDAY.date, whole_week=True)


@pytest.fixture(params=["memory", pytest.param("supabase", marks=pytest.mark.database)])
def tasks(request: pytest.FixtureRequest) -> TaskRepository:
    repository: TaskRepository = MemoryTasks()
    if request.param == "supabase":
        user_id = request.getfixturevalue("new_user")()
        repository = SupabaseTasks(request.getfixturevalue("supabase"), user_id)
    for task in (MONDAY, TUESDAY, WEDNESDAY):
        repository.save(task)
    return repository


def test_finds_a_saved_task_by_its_id(tasks: TaskRepository) -> None:
    assert tasks.get(TUESDAY.id) == TUESDAY


@pytest.mark.parametrize("unknown", ["unknown", "", task_id(9)])
def test_unknown_id_returns_none_and_deletes_nothing(
    tasks: TaskRepository, unknown: str
) -> None:
    tasks.delete(unknown, NOON)

    assert tasks.get(unknown) is None
    assert len(tasks.between(MONDAY.date, WEDNESDAY.date)) == 3


def test_every_value_is_kept(tasks: TaskRepository) -> None:
    task = Task(
        id=task_id(5),
        title='Ñu, "comillas" y 100 %',
        date=MONDAY.date,
        time=dt.time(9, 5),
        duration_minutes=45,
        status=TaskStatus.DONE,
        times_postponed=2,
        closed_at=NOON,
    )

    tasks.save(task)

    assert tasks.get(task.id) == task


def test_saving_the_same_id_replaces_the_task(tasks: TaskRepository) -> None:
    timed = replace(MONDAY, time=dt.time(10))
    tasks.save(timed)
    moved = replace(timed, date=TUESDAY.date, time=None)

    tasks.save(moved)

    assert tasks.get(MONDAY.id) == moved
    assert tasks.between(MONDAY.date, MONDAY.date) == []


def test_several_tasks_are_saved_together(tasks: TaskRepository) -> None:
    planned = [
        replace(MONDAY, time=dt.time(10), duration_minutes=30),
        replace(WEEK, date=TUESDAY.date, whole_week=False, time=dt.time(12)),
    ]

    tasks.save_all(planned)

    assert [tasks.get(task.id) for task in planned] == planned
    assert tasks.get(TUESDAY.id) == TUESDAY


def test_deletes_only_that_task(tasks: TaskRepository) -> None:
    tasks.delete(TUESDAY.id, NOON)

    assert tasks.get(TUESDAY.id) is None
    found = tasks.between(MONDAY.date, WEDNESDAY.date)
    assert {task.id for task in found} == {MONDAY.id, WEDNESDAY.id}


def test_deleted_task_is_in_no_read_and_a_late_save_does_not_bring_it_back(
    tasks: TaskRepository,
) -> None:
    tasks.delete(TUESDAY.id, NOON)

    tasks.save(replace(TUESDAY, title="Tarde"))
    tasks.save_all([replace(TUESDAY, title="Tarde"), replace(MONDAY, title="Otra")])

    assert tasks.get(TUESDAY.id) is None
    assert tasks.between(TUESDAY.date, TUESDAY.date) == []
    pending = tasks.pending_before(WEDNESDAY.date)
    assert [task.title for task in pending] == ["Otra"]


def test_range_includes_both_ends(tasks: TaskRepository) -> None:
    found = tasks.between(MONDAY.date, TUESDAY.date)

    assert {task.id for task in found} == {MONDAY.id, TUESDAY.id}


def test_range_without_tasks_is_empty(tasks: TaskRepository) -> None:
    assert tasks.between(dt.date(2031, 1, 1), dt.date(2031, 1, 2)) == []


def test_task_of_a_week_is_found_from_any_of_its_days(tasks: TaskRepository) -> None:
    tasks.save(WEEK)

    assert tasks.between(dt.date(2030, 1, 20), dt.date(2030, 1, 25)) == [WEEK]
    assert tasks.between(dt.date(2030, 1, 17), dt.date(2030, 1, 17)) == [WEEK]
    assert tasks.between(dt.date(2030, 1, 21), dt.date(2030, 1, 25)) == []


def test_pending_before_a_day_has_only_what_is_overdue(tasks: TaskRepository) -> None:
    last_week = Task(
        id=task_id(5), title="Antigua", date=dt.date(2030, 1, 7), whole_week=True
    )
    tasks.save(WEEK)
    tasks.save(last_week)
    tasks.save(replace(MONDAY, id=task_id(6), status=TaskStatus.DONE))
    tasks.save(replace(MONDAY, id=task_id(7), status=TaskStatus.SKIPPED))

    def found(day: int) -> set[str]:
        return {task.id for task in tasks.pending_before(dt.date(2030, 1, day))}

    assert found(13) == set()
    assert found(14) == {last_week.id}
    assert found(16) == {last_week.id, MONDAY.id, TUESDAY.id}
    everything = {last_week.id, MONDAY.id, TUESDAY.id, WEDNESDAY.id}
    assert found(20) == everything
    assert found(21) == everything | {WEEK.id}


def test_completed_tasks_are_found_by_their_instant(tasks: TaskRepository) -> None:
    def closed(number: int, at: dt.datetime, status: TaskStatus) -> Task:
        return replace(MONDAY, id=task_id(number), status=status, closed_at=at)

    second = dt.timedelta(seconds=1)
    end = NOON + dt.timedelta(hours=1)
    first = closed(11, NOON, TaskStatus.DONE)
    last = closed(12, end - second, TaskStatus.DONE)
    deleted = closed(13, NOON, TaskStatus.DONE)
    tasks.save_all(
        [
            first,
            last,
            deleted,
            closed(14, NOON - second, TaskStatus.DONE),
            closed(15, end, TaskStatus.DONE),
            closed(16, NOON, TaskStatus.SKIPPED),
            closed(17, NOON, TaskStatus.PENDING),
            replace(MONDAY, id=task_id(18), status=TaskStatus.DONE),
        ]
    )
    tasks.delete(deleted.id, NOON)

    found = tasks.completed_between(NOON, end)

    assert sorted(found, key=lambda task: task.id) == [first, last]


@pytest.mark.database
def test_tasks_of_another_user_cannot_be_read_changed_or_deleted(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    owner = SupabaseTasks(supabase, new_user())
    other = SupabaseTasks(supabase, new_user())
    owner.save(MONDAY)

    assert other.get(MONDAY.id) is None
    assert other.between(MONDAY.date, MONDAY.date) == []
    assert other.pending_before(WEDNESDAY.date) == []
    done = replace(TUESDAY, status=TaskStatus.DONE, closed_at=NOON)
    owner.save(done)
    assert other.completed_between(NOON, NOON + dt.timedelta(hours=1)) == []
    other.save(replace(MONDAY, title="Changed"))
    assert owner.get(MONDAY.id) == MONDAY
    other.delete(MONDAY.id, NOON)
    assert owner.get(MONDAY.id) == MONDAY


@pytest.mark.database
def test_deleted_task_keeps_its_row_and_its_first_instant(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    user_id = new_user()
    tasks = SupabaseTasks(supabase, user_id)
    tasks.save_all([MONDAY, TUESDAY])

    tasks.delete(MONDAY.id, NOON)
    tasks.delete(MONDAY.id, NOON + dt.timedelta(hours=1))

    response = (
        supabase.table("tasks")
        .select("title,deleted_at")
        .eq("user_id", str(user_id))
        .order("date")
        .execute()
    )
    assert response.data == [
        {"title": "Dentista", "deleted_at": "2030-01-14T11:00:00+00:00"},
        {"title": "Gimnasio", "deleted_at": None},
    ]


@pytest.mark.database
def test_failure_of_one_task_leaves_all_of_them_unchanged(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    tasks = SupabaseTasks(supabase, new_user())
    tasks.save_all([MONDAY, TUESDAY])
    rejected_by_the_table = replace(TUESDAY, times_postponed=-1)

    with pytest.raises(StorageUnavailableError):
        tasks.save_all([replace(MONDAY, title="Changed"), rejected_by_the_table])

    assert tasks.get(MONDAY.id) == MONDAY
    assert tasks.get(TUESDAY.id) == TUESDAY
