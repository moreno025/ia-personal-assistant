"""Use cases of the tasks and the port that stores them."""

import datetime as dt
from collections.abc import Callable
from dataclasses import replace
from typing import Protocol
from uuid import uuid4

from domain.task import InvalidTaskError, Task, TaskStatus

MAX_AGENDA_DAYS = 31


class TaskNotFoundError(Exception):
    """There is no task with that id."""


class TaskRepository(Protocol):
    """Port: any place that can store tasks."""

    def save(self, task: Task) -> None:
        """Add the task, or replace the one with the same id."""
        ...

    def get(self, task_id: str) -> Task | None:
        """Return the task, or None if it does not exist."""
        ...

    def delete(self, task_id: str) -> None:
        """Delete the task, if it exists."""
        ...

    def between(self, start: dt.date, end: dt.date) -> list[Task]:
        """Return the tasks that share a day with the range, in any order."""
        ...


class Tasks:
    """Create, look up and change the tasks of the user."""

    def __init__(
        self, repository: TaskRepository, now: Callable[[], dt.datetime]
    ) -> None:
        """Receive the storage and a clock in the time zone of the user."""
        self._repository = repository
        self._now = now

    def create(
        self,
        title: str,
        date: dt.date | None,
        time: dt.time | None = None,
        duration_minutes: int | None = None,
        whole_week: bool = False,
    ) -> Task:
        """Save a new pending task, or raise InvalidTaskError."""
        task = self.draft(title, date, time, duration_minutes, whole_week)
        self.add(task)
        return task

    def draft(
        self,
        title: str,
        date: dt.date | None,
        time: dt.time | None = None,
        duration_minutes: int | None = None,
        whole_week: bool = False,
    ) -> Task:
        """Build a valid task without saving it. Without date, it is for this week."""
        task = Task(
            id=str(uuid4()),
            title=title,
            date=date or self._now().date(),
            time=time,
            duration_minutes=duration_minutes,
            whole_week=whole_week or date is None,
        )
        self._reject_past(task)
        return task

    def add(self, task: Task) -> None:
        """Save a draft, or raise InvalidTaskError if there is an identical task."""
        self._reject_identical(task)
        self._repository.save(task)

    def agenda(self, start: dt.date, end: dt.date) -> list[Task]:
        """Return the tasks of some days in order, or raise InvalidTaskError."""
        if end < start:
            raise InvalidTaskError("The range ends before it starts")
        if (end - start).days + 1 > MAX_AGENDA_DAYS:
            raise InvalidTaskError(
                f"The range must not have more than {MAX_AGENDA_DAYS} days"
            )
        return sorted(self._repository.between(start, end), key=_agenda_order)

    def move(
        self,
        task_id: str,
        date: dt.date | None = None,
        time: dt.time | None = None,
        whole_week: bool = False,
    ) -> Task:
        """Change the day, the time or both, and keep what is not given.

        With `whole_week`, leave the task for any day of the week of that date.
        Raise TaskNotFoundError or InvalidTaskError if it is not possible.
        """
        task = self.find(task_id)
        if task.status is TaskStatus.DONE:
            raise InvalidTaskError("The task is already done")
        if date is None and time is None and not whole_week:
            raise InvalidTaskError("A new date or a new time is missing")
        moved = replace(
            task,
            date=date or task.date,
            time=time if whole_week else time or task.time,
            whole_week=whole_week or (task.whole_week and date is None),
        )
        self._reject_past(moved)
        if moved.last_day > task.last_day:
            moved = replace(moved, times_postponed=task.times_postponed + 1)
        self._repository.save(moved)
        return moved

    def complete(self, task_id: str) -> Task:
        """Mark a task as done, or raise TaskNotFoundError."""
        done = replace(self.find(task_id), status=TaskStatus.DONE)
        self._repository.save(done)
        return done

    def delete(self, task_id: str) -> Task:
        """Delete a task permanently and return it, or raise TaskNotFoundError."""
        task = self.find(task_id)
        self._repository.delete(task_id)
        return task

    def find(self, task_id: str) -> Task:
        """Return a task, or raise TaskNotFoundError."""
        task = self._repository.get(task_id)
        if task is None:
            raise TaskNotFoundError("There is no task with that id")
        return task

    def _reject_past(self, task: Task) -> None:
        today = self._now().date()
        if task.last_day < today:
            raise InvalidTaskError(f"The date is in the past: today is {today}")

    def _reject_identical(self, new: Task) -> None:
        for task in self._repository.between(new.date, new.date):
            if (
                task.status is TaskStatus.PENDING
                and task.title.casefold() == new.title.casefold()
                and (task.date, task.time, task.whole_week)
                == (new.date, new.time, new.whole_week)
            ):
                raise InvalidTaskError("The same task already exists")


def _agenda_order(task: Task) -> tuple[bool, dt.date, bool, dt.time]:
    """Sort by day and time. Without time go first in the day; weeks, at the end."""
    return task.whole_week, task.date, task.time is not None, task.time or dt.time.min
