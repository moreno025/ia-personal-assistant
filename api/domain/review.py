"""What the review of a day is and when it is due."""

import datetime as dt
from collections.abc import Iterable
from dataclasses import dataclass, replace

from domain.task import Task, TaskStatus

MAX_REASON_LENGTH = 500


class InvalidReasonError(Exception):
    """A reason cannot be added. The message explains why to the model."""


def is_due(now: dt.datetime, review_time: dt.time) -> bool:
    """Tell whether the chosen time has passed today, in the time zone of `now`."""
    return now.time() >= review_time


@dataclass(frozen=True)
class ReviewedTask:
    """A task as it was when the day was reviewed."""

    task_id: str
    title: str
    last_day: dt.date


@dataclass(frozen=True)
class Review:
    """What happened with the tasks of a day. Only its reasons can change later.

    `pending` has the tasks that could not wait for another day, and `overdue` the
    ones that were already late.
    """

    date: dt.date
    done: tuple[ReviewedTask, ...] = ()
    pending: tuple[ReviewedTask, ...] = ()
    overdue: tuple[ReviewedTask, ...] = ()
    reasons: str | None = None

    @property
    def undone(self) -> tuple[ReviewedTask, ...]:
        """Return every task that was not done, those of the day first."""
        return self.pending + self.overdue

    @property
    def is_empty(self) -> bool:
        """Tell whether there is nothing to talk about."""
        return not (self.done or self.undone)

    def with_reason(self, reason: str, today: dt.date) -> "Review":
        """Return the review with one more reason, or raise InvalidReasonError."""
        reason = reason.strip()
        if not 1 <= len(reason) <= MAX_REASON_LENGTH:
            raise InvalidReasonError(
                f"The reason must have between 1 and {MAX_REASON_LENGTH} characters"
            )
        if self.date < today - dt.timedelta(days=1):
            raise InvalidReasonError(
                f"The last review is of {self.date}: only the one of today or "
                "yesterday accepts reasons"
            )
        return replace(
            self, reasons=f"{self.reasons}\n{reason}" if self.reasons else reason
        )


def review_day(
    day: dt.date,
    completed: Iterable[Task],
    agenda: Iterable[Task],
    overdue: Iterable[Task],
) -> Review:
    """Build the review of a day from its tasks, and keep their order."""
    return Review(
        day,
        done=_photograph(completed),
        pending=_photograph(
            task
            for task in agenda
            if task.status is TaskStatus.PENDING and task.last_day == day
        ),
        overdue=_photograph(overdue),
    )


def _photograph(tasks: Iterable[Task]) -> tuple[ReviewedTask, ...]:
    return tuple(ReviewedTask(task.id, task.title, task.last_day) for task in tasks)
