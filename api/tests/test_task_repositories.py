"""Test that every place that stores tasks behaves in the same way."""

import datetime as dt
from collections.abc import Callable
from dataclasses import replace
from uuid import UUID

import pytest
from postgrest import SyncPostgrestClient

from adapters.outbound.memory_tasks import MemoryTasks
from adapters.outbound.supabase_tasks import SupabaseTasks
from application.tasks import TaskRepository
from domain.task import Task, TaskStatus


def task_id(number: int) -> str:
    return f"10000000-0000-4000-8000-{number:012}"


MONDAY = Task(id=task_id(1), title="Dentista", date=dt.date(2030, 1, 14))
TUESDAY = Task(id=task_id(2), title="Gimnasio", date=dt.date(2030, 1, 15))
WEDNESDAY = Task(id=task_id(3), title="Compra", date=dt.date(2030, 1, 16))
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
    tasks.delete(unknown)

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


def test_deletes_only_that_task(tasks: TaskRepository) -> None:
    tasks.delete(TUESDAY.id)

    assert tasks.get(TUESDAY.id) is None
    found = tasks.between(MONDAY.date, WEDNESDAY.date)
    assert {task.id for task in found} == {MONDAY.id, WEDNESDAY.id}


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


@pytest.mark.database
def test_tasks_of_another_user_cannot_be_read_changed_or_deleted(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    owner = SupabaseTasks(supabase, new_user())
    other = SupabaseTasks(supabase, new_user())
    owner.save(MONDAY)

    assert other.get(MONDAY.id) is None
    assert other.between(MONDAY.date, MONDAY.date) == []
    other.save(replace(MONDAY, title="Changed"))
    assert owner.get(MONDAY.id) == MONDAY
    other.delete(MONDAY.id)
    assert owner.get(MONDAY.id) == MONDAY
