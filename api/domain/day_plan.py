"""What the plan of a day is and the rules that its schedule always follows."""

import datetime as dt
from dataclasses import dataclass
from itertools import combinations

ASSUMED_DURATION_MINUTES = 60


def overlap(
    first_start: int, first_end: int, second_start: int, second_end: int
) -> bool:
    """Tell whether two stretches of time share a moment, in minutes of the day.

    The end is not included: one can start when the other one ends.
    """
    return first_start < second_end and second_start < first_end


@dataclass(frozen=True)
class PlanEntry:
    """A task in the schedule. A fixed one already had that time.

    Only a fixed task can have no duration, and then one hour is assumed.
    """

    task_id: str
    title: str
    time: dt.time
    duration_minutes: int | None
    fixed: bool = False
    duration_proposed: bool = False

    @property
    def start_minute(self) -> int:
        """Return the minute of the day at which it starts."""
        return _minute_of_day(self.time)

    @property
    def end_minute(self) -> int:
        """Return the minute of the day at which it ends, 1440 or more at midnight."""
        return self.start_minute + (self.duration_minutes or ASSUMED_DURATION_MINUTES)

    def overlaps(self, other: "PlanEntry") -> bool:
        """Tell whether both tasks need the same moment."""
        return overlap(
            self.start_minute, self.end_minute, other.start_minute, other.end_minute
        )

    def is_within(self, start: dt.time, end: dt.time) -> bool:
        """Tell whether it starts and ends between two times."""
        return _minute_of_day(
            start
        ) <= self.start_minute and self.end_minute <= _minute_of_day(end)

    def touches(self, start: dt.time, end: dt.time) -> bool:
        """Tell whether some part of it is between two times."""
        return overlap(
            self.start_minute,
            self.end_minute,
            _minute_of_day(start),
            _minute_of_day(end),
        )


@dataclass(frozen=True)
class DayPlan:
    """A schedule for a day, between two times and in order."""

    date: dt.date
    start: dt.time
    end: dt.time
    entries: tuple[PlanEntry, ...]

    @property
    def proposed(self) -> tuple[PlanEntry, ...]:
        """Return the tasks that receive a time with this plan."""
        return tuple(entry for entry in self.entries if not entry.fixed)


def schedule_problems(
    entries: tuple[PlanEntry, ...], start: dt.time, end: dt.time
) -> list[str]:
    """Explain every rule that a schedule breaks.

    What was already fixed is respected, even if it is outside the hours or overlaps
    another fixed task.
    """
    outside = [
        f"{_describe(entry)} is not between {start:%H:%M} and {end:%H:%M}"
        for entry in entries
        if not entry.fixed and not entry.is_within(start, end)
    ]
    overlapping = [
        f"{_describe(first)} overlaps {_describe(second)}"
        for first, second in combinations(entries, 2)
        if not (first.fixed and second.fixed) and first.overlaps(second)
    ]
    return outside + overlapping


def _minute_of_day(time: dt.time) -> int:
    return time.hour * 60 + time.minute


def _describe(entry: PlanEntry) -> str:
    hours, minutes = divmod(entry.end_minute, 60)
    return f"'{entry.title}' ({entry.time:%H:%M}-{hours:02}:{minutes:02})"
