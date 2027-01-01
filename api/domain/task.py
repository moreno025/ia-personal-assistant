"""What a task is and the rules it always follows."""

import datetime as dt
from dataclasses import dataclass
from enum import StrEnum

MAX_TITLE_LENGTH = 200
MAX_DURATION_MINUTES = 24 * 60


class TaskStatus(StrEnum):
    """Situation of a task."""

    PENDING = "pending"
    DONE = "done"
    SKIPPED = "skipped"


class InvalidTaskReason(StrEnum):
    """Rule of the tasks that is not met."""

    INVALID_TITLE = "invalid_title"
    INVALID_DURATION = "invalid_duration"
    MISSING_DAY = "missing_day"
    PAST_DATE = "past_date"
    DUPLICATE = "duplicate"
    NOT_PENDING = "not_pending"
    NO_CHANGES = "no_changes"
    INVALID_RANGE = "invalid_range"


class InvalidTaskError(Exception):
    """A rule of the tasks is not met. The message explains which one to the model."""

    def __init__(self, reason: InvalidTaskReason, message: str) -> None:
        super().__init__(message)
        self.reason = reason


@dataclass(frozen=True)
class Task:
    """Something to do on a day or, with `whole_week`, on any day of a week.

    Dates and times are those of the user. The date of a week is its Monday.
    `closed_at` is the instant at which it was done or skipped, if it is known.
    """

    id: str
    title: str
    date: dt.date
    time: dt.time | None = None
    duration_minutes: int | None = None
    whole_week: bool = False
    status: TaskStatus = TaskStatus.PENDING
    times_postponed: int = 0
    closed_at: dt.datetime | None = None

    def __post_init__(self) -> None:
        # A frozen dataclass does not allow self.title = ...
        object.__setattr__(self, "title", self.title.strip())
        if self.whole_week:
            monday = self.date - dt.timedelta(days=self.date.weekday())
            object.__setattr__(self, "date", monday)
            if self.time is not None:
                raise InvalidTaskError(
                    InvalidTaskReason.MISSING_DAY,
                    "The day is missing: a time needs a day",
                )
        if not 1 <= len(self.title) <= MAX_TITLE_LENGTH:
            raise InvalidTaskError(
                InvalidTaskReason.INVALID_TITLE,
                f"The title must have between 1 and {MAX_TITLE_LENGTH} characters",
            )
        if (
            self.duration_minutes is not None
            and not 1 <= self.duration_minutes <= MAX_DURATION_MINUTES
        ):
            raise InvalidTaskError(
                InvalidTaskReason.INVALID_DURATION,
                f"The duration must be between 1 and {MAX_DURATION_MINUTES} minutes",
            )

    @property
    def last_day(self) -> dt.date:
        """Return the last day on which the task can be done."""
        return self.date + dt.timedelta(days=6) if self.whole_week else self.date

    def is_overdue(self, today: dt.date) -> bool:
        """Tell whether the task is still pending and its last day has passed."""
        return self.status is TaskStatus.PENDING and self.last_day < today
