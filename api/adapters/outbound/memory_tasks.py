"""Outbound adapter: tasks kept in memory, for tests and evals."""

import datetime as dt
from collections.abc import Sequence

from domain.task import Task, TaskStatus


class MemoryTasks:
    """Implement the TaskRepository port with a dictionary."""

    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}
        self._deleted: dict[str, dt.datetime] = {}

    def save(self, task: Task) -> None:
        """Add the task, or replace the one with the same id."""
        if task.id not in self._deleted:
            self._tasks[task.id] = task

    def save_all(self, tasks: Sequence[Task]) -> None:
        """Save several tasks: all of them or none."""
        self._tasks |= {task.id: task for task in tasks if task.id not in self._deleted}

    def get(self, task_id: str) -> Task | None:
        """Return the task, or None if it does not exist."""
        return self._tasks.get(task_id)

    def delete(self, task_id: str, at: dt.datetime) -> None:
        """Hide the task from every read, if it exists, and keep when it happened."""
        if self._tasks.pop(task_id, None):
            self._deleted[task_id] = at

    def between(self, start: dt.date, end: dt.date) -> list[Task]:
        """Return the tasks that share a day with the range, in any order."""
        # The copy allows another request to save a task during the loop.
        return [
            task
            for task in list(self._tasks.values())
            if task.date <= end and task.last_day >= start
        ]

    def pending_before(self, day: dt.date) -> list[Task]:
        """Return the pending tasks whose last day is before that one, in any order."""
        return [task for task in list(self._tasks.values()) if task.is_overdue(day)]

    def completed_between(self, start: dt.datetime, end: dt.datetime) -> list[Task]:
        """Return the tasks done from `start` and before `end`, in any order."""
        return [
            task
            for task in list(self._tasks.values())
            if task.status is TaskStatus.DONE
            and task.closed_at is not None
            and start <= task.closed_at < end
        ]
