"""Test the plan of a day with tasks in memory and a fixed clock."""

import datetime as dt
from collections.abc import Sequence

import pytest

from adapters.outbound.memory_tasks import MemoryTasks
from application.day_plan import DayPlanner, InvalidPlanError, Placement
from application.storage import StorageUnavailableError
from application.tasks import Tasks
from domain.day_plan import DayPlan, PlanEntry, overlap
from domain.task import Task, TaskStatus

TODAY = dt.date(2030, 1, 15)
TOMORROW = dt.date(2030, 1, 16)
DENTIST = Task("dentist", "Dentista", TOMORROW, dt.time(10))
MILK = Task("milk", "Comprar leche", TOMORROW)
GYM = Task("gym", "Gimnasio", TODAY, duration_minutes=90, whole_week=True)


@pytest.mark.parametrize(
    ("second", "expected"),
    [
        ((660, 720), False),
        ((540, 600), False),
        ((630, 690), True),
        ((570, 630), True),
        ((615, 630), True),
        ((540, 720), True),
        ((600, 615), True),
        ((600, 660), True),
    ],
    ids=[
        "next",
        "previous",
        "ends later",
        "starts earlier",
        "inside",
        "around",
        "same start",
        "identical",
    ],
)
def test_overlap_of_two_stretches(second: tuple[int, int], expected: bool) -> None:
    first = (600, 660)

    assert overlap(*first, *second) is expected
    assert overlap(*second, *first) is expected


class Clock:
    """A time that a test can change."""

    def __init__(self) -> None:
        self.now = dt.datetime(2030, 1, 15, 17, 30, 40, tzinfo=dt.UTC)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def repository() -> MemoryTasks:
    repository = MemoryTasks()
    repository.save_all([DENTIST, MILK, GYM])
    return repository


@pytest.fixture
def planner(repository: MemoryTasks, clock: Clock) -> DayPlanner:
    return DayPlanner(Tasks(repository, lambda: clock.now))


def at(
    task: Task, hour: int, minute: int = 0, duration: int | None = None
) -> Placement:
    return Placement(task.id, dt.time(hour, minute), duration)


def stored(repository: MemoryTasks) -> list[Task]:
    return repository.between(dt.date(2030, 1, 1), dt.date(2030, 1, 31))


def test_plan_is_built_around_the_appointment_and_changes_nothing(
    planner: DayPlanner, repository: MemoryTasks
) -> None:
    before = stored(repository)

    proposal = planner.propose(TOMORROW, [at(GYM, 18, 0, 30), at(MILK, 11, 0, 30)])

    assert proposal.left_out == []
    assert proposal.plan == DayPlan(
        TOMORROW,
        dt.time(9),
        dt.time(21),
        (
            PlanEntry("dentist", "Dentista", dt.time(10), None, fixed=True),
            PlanEntry("milk", "Comprar leche", dt.time(11), 30, duration_proposed=True),
            PlanEntry("gym", "Gimnasio", dt.time(18), 90),
        ),
    )
    assert stored(repository) == before


@pytest.mark.parametrize(
    ("placements", "reason"),
    [
        ([], "no tasks"),
        ([at(MILK, 10, 30, 30)], "'Dentista' (10:00-11:00) overlaps 'Comprar leche'"),
        ([at(MILK, 9, 30, 31)], "overlaps 'Dentista'"),
        ([at(MILK, 12, 0, 60), at(GYM, 12, 30)], "overlaps 'Gimnasio' (12:30-14:00)"),
        ([at(MILK, 12)], "'Comprar leche' has no duration"),
        ([at(MILK, 12, 0, 0)], "between 1 and 1440"),
        ([at(MILK, 12, 0, 1441)], "between 1 and 1440"),
        ([at(MILK, 12, 0, 30), at(MILK, 14, 0, 30)], "more than once"),
        ([at(DENTIST, 12)], "'Dentista' already has a time, 10:00"),
        ([at(MILK, 8, 59, 30)], "is not between 09:00 and 21:00"),
        ([at(MILK, 20, 31, 30)], "(20:31-21:01) is not between"),
        ([at(MILK, 23, 30, 60)], "(23:30-24:30) is not between"),
        ([Placement("unknown", dt.time(12), 30)], "no task with the id unknown"),
    ],
)
def test_invalid_plan_is_rejected_with_the_reason(
    planner: DayPlanner, placements: list[Placement], reason: str
) -> None:
    with pytest.raises(InvalidPlanError) as error:
        planner.propose(TOMORROW, placements)

    assert reason in str(error.value)


def test_limits_of_the_hours_and_of_the_appointment_are_accepted(
    planner: DayPlanner,
) -> None:
    planner.propose(TOMORROW, [at(MILK, 9, 0, 60), at(GYM, 19, 30)])


def test_every_problem_is_explained_at_once(planner: DayPlanner) -> None:
    with pytest.raises(InvalidPlanError) as error:
        planner.propose(TOMORROW, [at(DENTIST, 12), at(MILK, 7, 0, 30), at(GYM, 10)])

    for title in ("Dentista", "Comprar leche", "Gimnasio"):
        assert f"'{title}'" in str(error.value)


@pytest.mark.parametrize(
    "task",
    [
        Task("other", "Otra", dt.date(2030, 1, 17)),
        Task("other", "Otra", dt.date(2030, 1, 14)),
        Task("other", "Otra", dt.date(2030, 1, 21), whole_week=True),
        Task("other", "Otra", TOMORROW, status=TaskStatus.DONE),
        Task("other", "Otra", TOMORROW, status=TaskStatus.SKIPPED),
    ],
)
def test_tasks_of_other_days_or_not_pending_are_not_planned(
    planner: DayPlanner, repository: MemoryTasks, task: Task
) -> None:
    repository.save(task)

    with pytest.raises(InvalidPlanError, match="other|Otra"):
        planner.propose(TOMORROW, [at(task, 12, 0, 30)])
    assert task not in planner.propose(TOMORROW, [at(MILK, 12, 0, 30)]).left_out


def test_finished_appointments_leave_their_time_free(
    planner: DayPlanner, repository: MemoryTasks
) -> None:
    repository.save(
        Task("dentist", "Dentista", TOMORROW, dt.time(10), status=TaskStatus.DONE)
    )

    plan = planner.propose(TOMORROW, [at(MILK, 10, 0, 30)]).plan

    assert [entry.task_id for entry in plan.entries] == ["milk"]


def test_fixed_tasks_can_overlap_each_other(
    planner: DayPlanner, repository: MemoryTasks
) -> None:
    repository.save(Task("call", "Llamada", TOMORROW, dt.time(10, 30)))

    assert len(planner.propose(TOMORROW, [at(MILK, 12, 0, 30)]).plan.entries) == 3


def test_tasks_left_out_are_returned(planner: DayPlanner) -> None:
    assert planner.propose(TOMORROW, [at(MILK, 12, 0, 30)]).left_out == [GYM]


def test_hours_of_the_user_replace_the_default_ones(planner: DayPlanner) -> None:
    hours = (dt.time(16), dt.time(20))

    plan = planner.propose(TOMORROW, [at(GYM, 18, 30)], *hours).plan

    assert (plan.start, plan.end) == hours
    assert [entry.task_id for entry in plan.entries] == ["gym"]
    for hour in (15, 19):
        with pytest.raises(InvalidPlanError, match="16:00 and 20:00"):
            planner.propose(TOMORROW, [at(GYM, hour)], *hours)


def test_plan_of_today_starts_now(planner: DayPlanner) -> None:
    plan = planner.propose(TODAY, [at(GYM, 17, 30)]).plan

    assert (plan.start, plan.end) == (dt.time(17, 30), dt.time(21))
    with pytest.raises(InvalidPlanError, match="17:30 and 21:00"):
        planner.propose(TODAY, [at(GYM, 17, 29)])


def test_days_and_hours_that_have_passed_are_rejected(
    planner: DayPlanner, clock: Clock
) -> None:
    with pytest.raises(InvalidPlanError, match="today is 2030-01-15"):
        planner.propose(dt.date(2030, 1, 14), [at(GYM, 18)])
    with pytest.raises(InvalidPlanError, match="end before they start"):
        planner.propose(TOMORROW, [at(GYM, 18)], dt.time(20), dt.time(20))

    clock.now = clock.now.replace(hour=21, minute=30)
    with pytest.raises(InvalidPlanError, match="now it is 21:30"):
        planner.propose(TODAY, [at(GYM, 18)])


def propose(planner: DayPlanner) -> DayPlan:
    return planner.propose(TOMORROW, [at(MILK, 12, 0, 30), at(GYM, 18)]).plan


def test_saved_plan_is_the_one_that_was_shown(
    planner: DayPlanner, repository: MemoryTasks
) -> None:
    planner.save(propose(planner))

    assert repository.get("milk") == Task(
        "milk", "Comprar leche", TOMORROW, dt.time(12), 30
    )
    assert repository.get("gym") == Task("gym", "Gimnasio", TOMORROW, dt.time(18), 90)
    assert repository.get("dentist") == DENTIST


def test_plan_is_not_saved_twice(planner: DayPlanner) -> None:
    plan = propose(planner)
    planner.save(plan)

    with pytest.raises(InvalidPlanError, match="already has a time"):
        planner.save(plan)


@pytest.mark.parametrize(
    ("changed", "reason"),
    [
        (Task("milk", "Comprar leche", TOMORROW, dt.time(9)), "already has a time"),
        (Task("milk", "Leche", TOMORROW, status=TaskStatus.DONE), "already done"),
        (Task("milk", "Leche", dt.date(2030, 1, 17)), "no task with the id"),
        (Task("milk", "Leche", TOMORROW, duration_minutes=45), "duration of 'Leche'"),
        (Task("new", "Reunión", TOMORROW, dt.time(17, 30)), "overlaps 'Gimnasio'"),
        (None, "no task with the id"),
    ],
)
def test_plan_that_is_no_longer_valid_saves_nothing(
    planner: DayPlanner, repository: MemoryTasks, changed: Task | None, reason: str
) -> None:
    plan = propose(planner)
    if changed:
        repository.save(changed)
    else:
        repository.delete("milk", dt.datetime.now(dt.UTC))
    before = stored(repository)

    with pytest.raises(InvalidPlanError, match=reason):
        planner.save(plan)

    assert stored(repository) == before


def test_answer_can_be_later_but_not_another_day(
    planner: DayPlanner, repository: MemoryTasks, clock: Clock
) -> None:
    plan = planner.propose(TODAY, [at(GYM, 17, 30)]).plan

    clock.now += dt.timedelta(days=1)
    with pytest.raises(InvalidPlanError, match="has passed"):
        planner.save(plan)
    assert repository.get("gym") == GYM

    clock.now += dt.timedelta(days=-1, minutes=5)
    planner.save(plan)
    assert repository.get("gym") == Task("gym", "Gimnasio", TODAY, dt.time(17, 30), 90)


def test_failure_of_the_database_saves_nothing(clock: Clock) -> None:
    class BrokenTasks(MemoryTasks):
        def save_all(self, tasks: Sequence[Task]) -> None:
            raise StorageUnavailableError

    repository = BrokenTasks()
    repository.save(MILK)
    planner = DayPlanner(Tasks(repository, lambda: clock.now))

    with pytest.raises(StorageUnavailableError):
        planner.save(planner.propose(TOMORROW, [at(MILK, 12, 0, 30)]).plan)

    assert stored(repository) == [MILK]
