"""Use cases that propose a schedule for a day and save it."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass, replace

from application.tasks import Tasks
from domain.day_plan import DayPlan, PlanEntry, schedule_problems
from domain.task import MAX_DURATION_MINUTES, Task, TaskStatus

DEFAULT_START = dt.time(9)
DEFAULT_END = dt.time(21)


class InvalidPlanError(Exception):
    """A plan breaks its rules. The message explains all of them to the model."""

    def __init__(self, *problems: str) -> None:
        super().__init__("; ".join(problems))


@dataclass(frozen=True)
class Placement:
    """The time that someone wants to give to a task."""

    task_id: str
    time: dt.time
    duration_minutes: int | None = None


@dataclass(frozen=True)
class Proposal:
    """A valid plan that is not saved, and the tasks that were left out of it."""

    plan: DayPlan
    left_out: list[Task]


class DayPlanner:
    """Check the plan of a day and save it when the user has confirmed it."""

    def __init__(self, tasks: Tasks) -> None:
        self._tasks = tasks

    def propose(
        self,
        date: dt.date,
        placements: Sequence[Placement],
        start: dt.time | None = None,
        end: dt.time | None = None,
    ) -> Proposal:
        """Build a plan without saving anything, or raise InvalidPlanError.

        Today, the hours start at the current time at the earliest.
        """
        now = self._tasks.now()
        start, end = start or DEFAULT_START, end or DEFAULT_END
        if date < now.date():
            raise InvalidPlanError(f"The day is in the past: today is {now.date()}")
        if end <= start:
            raise InvalidPlanError("The hours end before they start")
        if date == now.date():
            start = max(start, dt.time(now.hour, now.minute))
            if end <= start:
                raise InvalidPlanError(
                    f"Those hours have already passed: now it is {now:%H:%M}"
                )
        found = self._tasks.agenda(date, date)
        plan = _build(date, start, end, placements, found)
        planned = {entry.task_id for entry in plan.entries}
        left_out = [
            task for task in found if _can_be_planned(task) and task.id not in planned
        ]
        return Proposal(plan, left_out)

    def save(self, plan: DayPlan) -> list[Task]:
        """Give each task its time in the plan: all of them or none.

        Raise InvalidPlanError if the plan is not valid anymore. The current time does
        not matter, because the user needs some minutes to answer.
        """
        today = self._tasks.now().date()
        if plan.date < today:
            raise InvalidPlanError(f"The day of the plan has passed: today is {today}")
        found = self._tasks.agenda(plan.date, plan.date)
        placements = [
            Placement(entry.task_id, entry.time, entry.duration_minutes)
            for entry in plan.proposed
        ]
        current = _build(plan.date, plan.start, plan.end, placements, found)
        durations = {entry.task_id: entry.duration_minutes for entry in plan.proposed}
        changed = [
            f"The duration of '{entry.title}' has changed"
            for entry in current.proposed
            if entry.duration_minutes != durations[entry.task_id]
        ]
        if changed:
            raise InvalidPlanError(*changed)
        tasks = {task.id: task for task in found}
        planned = [
            replace(
                tasks[entry.task_id],
                date=plan.date,
                whole_week=False,
                time=entry.time,
                duration_minutes=entry.duration_minutes,
            )
            for entry in current.proposed
        ]
        self._tasks.save_together(planned)
        return planned


def _build(
    date: dt.date,
    start: dt.time,
    end: dt.time,
    placements: Sequence[Placement],
    found: Sequence[Task],
) -> DayPlan:
    if not placements:
        raise InvalidPlanError("The plan has no tasks")
    tasks = {task.id: task for task in found}
    problems = []
    entries = [
        entry
        for task in found
        if task.status is TaskStatus.PENDING and task.time is not None
        if (entry := _fixed(task, task.time)).touches(start, end)
    ]
    placed: set[str] = set()
    for placement in placements:
        task = tasks.get(placement.task_id)
        if task is None:
            problems.append(
                f"There is no task with the id {placement.task_id} on {date} or for "
                "any day of its week"
            )
        elif reason := _reason_to_reject(task, placement, placed):
            problems.append(f"'{task.title}' {reason}")
        else:
            entries.append(
                PlanEntry(
                    task.id,
                    task.title,
                    placement.time,
                    task.duration_minutes or placement.duration_minutes,
                    duration_proposed=task.duration_minutes is None,
                )
            )
        placed.add(placement.task_id)
    ordered = tuple(sorted(entries, key=lambda entry: entry.time))
    problems += schedule_problems(ordered, start, end)
    if problems:
        raise InvalidPlanError(*problems)
    return DayPlan(date, start, end, ordered)


def _reason_to_reject(task: Task, placement: Placement, placed: set[str]) -> str | None:
    if task.id in placed:
        return "is more than once in the plan"
    if task.status is not TaskStatus.PENDING:
        return f"is already {task.status.value}"
    if task.time is not None:
        return f"already has a time, {task.time:%H:%M}, and a plan cannot move it"
    if task.duration_minutes is None:
        if placement.duration_minutes is None:
            return "has no duration: propose one"
        if not 1 <= placement.duration_minutes <= MAX_DURATION_MINUTES:
            return f"needs a duration between 1 and {MAX_DURATION_MINUTES} minutes"
    return None


def _fixed(task: Task, time: dt.time) -> PlanEntry:
    return PlanEntry(task.id, task.title, time, task.duration_minutes, fixed=True)


def _can_be_planned(task: Task) -> bool:
    return task.status is TaskStatus.PENDING and task.time is None
