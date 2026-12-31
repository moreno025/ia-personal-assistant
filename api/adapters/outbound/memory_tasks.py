"""Outbound adapter: tasks kept in memory, for tests and evals."""

import datetime as dt
from collections.abc import Sequence

from domain.task import Task


class MemoryTasks:
    """Implement the TaskRepository port with a dictionary."""

    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}

    def save(self, task: Task) -> None:
        """Add the task, or replace the one with the same id."""
        self._tasks[task.id] = task

    def save_all(self, tasks: Sequence[Task]) -> None:
        """Save several tasks: all of them or none."""
        self._tasks |= {task.id: task for task in tasks}

    def get(self, task_id: str) -> Task | None:
        """Return the task, or None if it does not exist."""
        return self._tasks.get(task_id)

    def delete(self, task_id: str) -> None:
        """Delete the task, if it exists."""
        self._tasks.pop(task_id, None)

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
