"""Use cases of the tasks and the port that stores them."""

import datetime as dt
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Protocol, TypedDict
from uuid import uuid4

from domain.task import InvalidTaskError, InvalidTaskReason, Task, TaskStatus

MAX_AGENDA_DAYS = 31


class TaskNotFoundError(Exception):
    """There is no task with that id."""


class TaskRepository(Protocol):
    """Port: any place that can store tasks."""

    def save(self, task: Task) -> None:
        """Add the task, or replace the one with the same id."""
        ...

    def save_all(self, tasks: Sequence[Task]) -> None:
        """Save several tasks: all of them or none."""
        ...

    def get(self, task_id: str) -> Task | None:
        """Return the task, or None if it does not exist."""
        ...

    def delete(self, task_id: str, at: dt.datetime) -> None:
        """Hide the task from every read, if it exists, and keep when it happened.

        Saving it later must not bring it back.
        """
        ...

    def between(self, start: dt.date, end: dt.date) -> list[Task]:
        """Return the tasks that share a day with the range, in any order."""
        ...

    def pending_before(self, day: dt.date) -> list[Task]:
        """Return the pending tasks whose last day is before that one, in any order."""
        ...

    def completed_between(self, start: dt.datetime, end: dt.datetime) -> list[Task]:
        """Return the tasks done from `start` and before `end`, in any order."""
        ...


class TaskChanges(TypedDict, total=False):
    """What changes in a task. A missing key keeps the value and None removes it."""

    title: str
    date: dt.date
    time: dt.time | None
    duration_minutes: int | None
    whole_week: bool


@dataclass(frozen=True)
class Overview:
    """The tasks of some days and the overdue ones, at the same moment."""

    today: dt.date
    tasks: list[Task]
    overdue: list[Task]


class Tasks:
    """Create, look up and change the tasks of the user."""

    def __init__(
        self, repository: TaskRepository, now: Callable[[], dt.datetime]
    ) -> None:
        """Receive the storage and a clock in the time zone of the user."""
        self._repository = repository
        self._now = now

    def now(self) -> dt.datetime:
        """Return the current time in the time zone of the user."""
        return self._now()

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
            raise InvalidTaskError(
                InvalidTaskReason.INVALID_RANGE, "The range ends before it starts"
            )
        if (end - start).days + 1 > MAX_AGENDA_DAYS:
            raise InvalidTaskError(
                InvalidTaskReason.INVALID_RANGE,
                f"The range must not have more than {MAX_AGENDA_DAYS} days",
            )
        return sorted(self._repository.between(start, end), key=_agenda_order)

    def overdue(self) -> list[Task]:
        """Return the pending tasks whose day or week has passed, oldest first."""
        return self.overdue_on(self._now().date())

    def overdue_on(self, day: dt.date) -> list[Task]:
        """Return the pending tasks that were already late that day, oldest first."""
        return sorted(self._repository.pending_before(day), key=_overdue_order)

    def completed_on(self, day: dt.date) -> list[Task]:
        """Return the tasks that were done that day, whatever their date is."""
        zone = self._now().tzinfo
        start = dt.datetime.combine(day, dt.time.min, zone)
        end = dt.datetime.combine(day + dt.timedelta(days=1), dt.time.min, zone)
        return sorted(
            self._repository.completed_between(start, end),
            key=lambda task: task.closed_at or start,
        )

    def overview(
        self, start: dt.date | None = None, end: dt.date | None = None
    ) -> Overview:
        """Return the agenda of some days, or of today, and the overdue tasks."""
        today = self._now().date()
        return Overview(
            today, self.agenda(start or today, end or today), self.overdue_on(today)
        )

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
        task = self._find_pending(task_id)
        if date is None and time is None and not whole_week:
            raise InvalidTaskError(
                InvalidTaskReason.NO_CHANGES, "A new date or a new time is missing"
            )
        moved = replace(
            task,
            date=date or task.date,
            time=time if whole_week else time or task.time,
            whole_week=whole_week or (task.whole_week and date is None),
        )
        self._reject_past(moved)
        return self._save_change(task, moved)

    def edit(self, task_id: str, changes: TaskChanges) -> Task:
        """Change the content of a pending task.

        A new date without `whole_week` leaves the task for that day, and a week
        removes the time. Raise TaskNotFoundError or InvalidTaskError if it is not
        possible.
        """
        task = self._find_pending(task_id)
        if not changes:
            raise InvalidTaskError(InvalidTaskReason.NO_CHANGES, "Nothing changes")
        whole_week = changes.get(
            "whole_week", task.whole_week and "date" not in changes
        )
        if task.whole_week and not whole_week and "date" not in changes:
            raise InvalidTaskError(InvalidTaskReason.MISSING_DAY, "The day is missing")
        edited = replace(
            task,
            title=changes.get("title", task.title),
            date=changes.get("date", task.date),
            time=changes.get("time", None if whole_week else task.time),
            duration_minutes=changes.get("duration_minutes", task.duration_minutes),
            whole_week=whole_week,
        )
        if (edited.date, edited.whole_week) != (task.date, task.whole_week):
            self._reject_past(edited)
        return self._save_change(task, edited)

    def save_together(self, tasks: Sequence[Task]) -> None:
        """Save several tasks whose changes were already checked: all or none."""
        self._repository.save_all(tasks)

    def complete(self, task_id: str) -> Task:
        """Mark a task as done, or raise TaskNotFoundError."""
        return self._close(self.find(task_id), TaskStatus.DONE)

    def skip(self, task_id: str) -> Task:
        """Mark a task as not done and not pending anymore, but keep it.

        Raise TaskNotFoundError, or InvalidTaskError if it is done.
        """
        task = self.find(task_id)
        if task.status is TaskStatus.DONE:
            raise _not_pending(task)
        return self._close(task, TaskStatus.SKIPPED)

    def reopen(self, task_id: str) -> Task:
        """Set a task back to pending, or raise TaskNotFoundError."""
        pending = replace(self.find(task_id), status=TaskStatus.PENDING, closed_at=None)
        self._repository.save(pending)
        return pending

    def delete(self, task_id: str) -> Task:
        """Delete a task and return it, or raise TaskNotFoundError."""
        task = self.find(task_id)
        self._repository.delete(task_id, self._now())
        return task

    def find(self, task_id: str) -> Task:
        """Return a task, or raise TaskNotFoundError."""
        task = self._repository.get(task_id)
        if task is None:
            raise TaskNotFoundError("There is no task with that id")
        return task

    def _close(self, task: Task, status: TaskStatus) -> Task:
        if task.status is status:
            return task
        closed = replace(task, status=status, closed_at=self._now())
        self._repository.save(closed)
        return closed

    def _find_pending(self, task_id: str) -> Task:
        task = self.find(task_id)
        if task.status is not TaskStatus.PENDING:
            raise _not_pending(task)
        return task

    def _save_change(self, before: Task, after: Task) -> Task:
        if after.last_day > before.last_day:
            after = replace(after, times_postponed=before.times_postponed + 1)
        self._repository.save(after)
        return after

    def _reject_past(self, task: Task) -> None:
        today = self._now().date()
        if task.last_day < today:
            raise InvalidTaskError(
                InvalidTaskReason.PAST_DATE,
                f"The date is in the past: today is {today}",
            )

    def _reject_identical(self, new: Task) -> None:
        for task in self._repository.between(new.date, new.date):
            if (
                task.status is TaskStatus.PENDING
                and task.title.casefold() == new.title.casefold()
                and (task.date, task.time, task.whole_week)
                == (new.date, new.time, new.whole_week)
            ):
                raise InvalidTaskError(
                    InvalidTaskReason.DUPLICATE, "The same task already exists"
                )


def _not_pending(task: Task) -> InvalidTaskError:
    return InvalidTaskError(
        InvalidTaskReason.NOT_PENDING, f"The task is already {task.status.value}"
    )


def _overdue_order(task: Task) -> tuple[dt.date, bool, dt.time]:
    return task.last_day, task.whole_week, task.time or dt.time.min


def _agenda_order(task: Task) -> tuple[bool, dt.date, bool, dt.time]:
    """Sort by day and time. Without time go first in the day; weeks, at the end."""
    return task.whole_week, task.date, task.time is not None, task.time or dt.time.min
