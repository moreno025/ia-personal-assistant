"""Example phrases and what must exist after answering them. All data is invented."""

import datetime as dt
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from domain.task import Task, TaskStatus

NOW = dt.datetime(2027, 3, 9, 11, 30, tzinfo=ZoneInfo("Europe/Madrid"))
PREVIOUS = NOW - dt.timedelta(minutes=2)
TODAY = NOW.date()
MONDAY = TODAY - dt.timedelta(days=1)
WEDNESDAY = TODAY + dt.timedelta(days=1)
THURSDAY = TODAY + dt.timedelta(days=2)
FRIDAY = TODAY + dt.timedelta(days=3)


@dataclass(frozen=True)
class Expected:
    """A task that must exist. The title only needs to contain the word."""

    word: str
    date: dt.date
    time: dt.time | None = None
    duration_minutes: int | None = None
    status: TaskStatus = TaskStatus.PENDING
    whole_week: bool = False


@dataclass(frozen=True)
class Case:
    """A phrase, the tasks before it and all the tasks that must exist after it.

    `asks` tells whether the reply must have a question. None if it does not matter.
    `previous` is the message before and its reply, sent two minutes earlier, and
    `deletion_requests` the ids that this reply asked to delete.
    """

    name: str
    message: str
    expected: tuple[Expected, ...]
    existing: tuple[Task, ...] = ()
    tool: str | None = None
    asks: bool | None = None
    previous: tuple[str, str] | None = None
    deletion_requests: tuple[str, ...] = ()


DENTIST = Task("t1", "Dentista", WEDNESDAY, dt.time(10))
DENTIST_WITHOUT_TIME = Task("t1", "Dentista", WEDNESDAY)
ASKED_TO_DELETE = (
    "Borra la cita del dentista de mañana",
    "¿Confirmas que borre «Dentista», mañana miércoles 10 de marzo a las 10:00?",
)
MILK = Task("t2", "Comprar leche", MONDAY, whole_week=True)
MILK_KEPT = Expected("leche", MONDAY, whole_week=True)
DENTIST_KEPT = Expected("dentista", WEDNESDAY, dt.time(10))

CASES = (
    Case("with_time", "Mañana tengo dentista a las 10", (DENTIST_KEPT,)),
    Case(
        "appointment_without_time",
        "Mañana tengo dentista",
        (Expected("dentista", WEDNESDAY),),
        asks=True,
    ),
    Case("no_day", "Tengo que comprar leche", (MILK_KEPT,)),
    Case(
        "two_tasks_with_weekday_and_duration",
        "Mañana tengo gimnasio a las 8 y el viernes a las 18:30 una reunión de una "
        "hora con el gestor",
        (
            Expected("gimnasio", WEDNESDAY, dt.time(8)),
            Expected("gestor", FRIDAY, dt.time(18, 30), 60),
        ),
    ),
    Case(
        "agenda",
        "¿Qué tengo mañana?",
        (DENTIST_KEPT, MILK_KEPT),
        existing=(DENTIST, MILK),
        tool="view_agenda",
    ),
    Case(
        "move_only_the_day",
        "Pasa el dentista de mañana al viernes",
        (Expected("dentista", FRIDAY, dt.time(10)),),
        existing=(DENTIST,),
    ),
    Case(
        "complete",
        "Ya he llamado al banco",
        (Expected("banco", TODAY, status=TaskStatus.DONE), DENTIST_KEPT),
        existing=(Task("t2", "Llamar al banco", TODAY), DENTIST),
    ),
    Case(
        "two_matches",
        "Marca como hecho lo del dentista",
        (DENTIST_KEPT, Expected("factura", THURSDAY)),
        existing=(DENTIST, Task("t2", "Pedir la factura al dentista", THURSDAY)),
        asks=True,
    ),
    Case(
        "delete_request",
        "Borra la cita del dentista de mañana",
        (DENTIST_KEPT,),
        existing=(DENTIST,),
        tool="delete_task",
        asks=True,
    ),
    Case(
        "delete_confirmed",
        "Sí",
        (MILK_KEPT,),
        existing=(DENTIST, MILK),
        previous=ASKED_TO_DELETE,
        deletion_requests=("t1",),
    ),
    Case(
        "delete_rejected",
        "No, déjala",
        (DENTIST_KEPT, MILK_KEPT),
        existing=(DENTIST, MILK),
        previous=ASKED_TO_DELETE,
        deletion_requests=("t1",),
    ),
    Case(
        "answer_to_a_question",
        "A las 10",
        (DENTIST_KEPT,),
        existing=(DENTIST_WITHOUT_TIME,),
        previous=(
            "Mañana tengo dentista",
            "Guardado: dentista, mañana miércoles 10 de marzo. ¿A qué hora es?",
        ),
    ),
    Case(
        "only_a_comment",
        "Uf, mañana voy a tope, no sé si llego a todo",
        (DENTIST_KEPT, Expected("informe", WEDNESDAY, dt.time(12))),
        existing=(DENTIST, Task("t2", "Acabar informe", WEDNESDAY, dt.time(12))),
    ),
    Case(
        "corrected_in_other_words",
        "Mañana a las 10 tengo cita para que me miren la muela",
        (DENTIST_KEPT,),
        existing=(DENTIST_WITHOUT_TIME,),
    ),
    Case(
        "same_activity_at_another_time",
        "Mañana también quiero dar un paseo a las 20:00",
        (
            Expected("paseo", WEDNESDAY, dt.time(9)),
            Expected("paseo", WEDNESDAY, dt.time(20)),
        ),
        existing=(Task("t1", "Paseo", WEDNESDAY, dt.time(9)),),
    ),
)
