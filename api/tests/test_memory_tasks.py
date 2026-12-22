"""Test the adapter that keeps the tasks in memory."""

import datetime as dt
from dataclasses import replace

import pytest

from adapters.outbound.memory_tasks import MemoryTasks
from application.tasks import TaskRepository
from domain.task import Task

MONDAY = Task(id="1", title="Dentista", date=dt.date(2030, 1, 14))
TUESDAY = Task(id="2", title="Gimnasio", date=dt.date(2030, 1, 15))
WEDNESDAY = Task(id="3", title="Compra", date=dt.date(2030, 1, 16))


@pytest.fixture
def tasks() -> TaskRepository:
    repository = MemoryTasks()
    for task in (MONDAY, TUESDAY, WEDNESDAY):
        repository.save(task)
    return repository


def test_finds_a_saved_task_by_its_id(tasks: TaskRepository) -> None:
    assert tasks.get("2") == TUESDAY


def test_unknown_id_returns_none(tasks: TaskRepository) -> None:
    assert tasks.get("unknown") is None


def test_saving_the_same_id_replaces_the_task(tasks: TaskRepository) -> None:
    moved = replace(MONDAY, date=TUESDAY.date)

    tasks.save(moved)

    assert tasks.get("1") == moved
    assert tasks.between(MONDAY.date, MONDAY.date) == []


def test_range_includes_both_ends(tasks: TaskRepository) -> None:
    found = tasks.between(MONDAY.date, TUESDAY.date)

    assert {task.id for task in found} == {"1", "2"}


def test_range_without_tasks_is_empty(tasks: TaskRepository) -> None:
    assert tasks.between(dt.date(2031, 1, 1), dt.date(2031, 1, 2)) == []


def test_each_repository_has_its_own_tasks(tasks: TaskRepository) -> None:
    assert MemoryTasks().get("1") is None


def test_task_of_a_week_is_found_from_any_of_its_days(tasks: TaskRepository) -> None:
    week = Task(id="4", title="Leche", date=MONDAY.date, whole_week=True)
    tasks.save(week)

    assert tasks.between(dt.date(2030, 1, 20), dt.date(2030, 1, 25)) == [week]
    assert tasks.between(dt.date(2030, 1, 21), dt.date(2030, 1, 25)) == []
