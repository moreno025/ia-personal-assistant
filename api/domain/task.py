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


class InvalidTaskError(Exception):
    """A rule of the tasks is not met. The message explains which one."""


@dataclass(frozen=True)
class Task:
    """Something to do on a day or, with `whole_week`, on any day of a week.

    Dates and times are those of the user. The date of a week is its Monday.
    """

    id: str
    title: str
    date: dt.date
    time: dt.time | None = None
    duration_minutes: int | None = None
    whole_week: bool = False
    status: TaskStatus = TaskStatus.PENDING
    times_postponed: int = 0

    def __post_init__(self) -> None:
        # A frozen dataclass does not allow self.title = ...
        object.__setattr__(self, "title", self.title.strip())
        if self.whole_week:
            monday = self.date - dt.timedelta(days=self.date.weekday())
            object.__setattr__(self, "date", monday)
            if self.time is not None:
                raise InvalidTaskError("The day is missing: a time needs a day")
        if not 1 <= len(self.title) <= MAX_TITLE_LENGTH:
            raise InvalidTaskError(
                f"The title must have between 1 and {MAX_TITLE_LENGTH} characters"
            )
        if (
            self.duration_minutes is not None
            and not 1 <= self.duration_minutes <= MAX_DURATION_MINUTES
        ):
            raise InvalidTaskError(
                f"The duration must be between 1 and {MAX_DURATION_MINUTES} minutes"
            )

    @property
    def last_day(self) -> dt.date:
        """Return the last day on which the task can be done."""
        return self.date + dt.timedelta(days=6) if self.whole_week else self.date
