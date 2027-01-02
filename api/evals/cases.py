"""Example phrases and what must exist after answering them. All data is invented."""

import datetime as dt
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from domain.day_plan import DayPlan, PlanEntry
from domain.memory import Memory, MemoryKind
from domain.review import Review, ReviewedTask
from domain.settings import AssistantSettings, Casualness, Language, Level
from domain.task import Task, TaskStatus

NOW = dt.datetime(2027, 3, 9, 11, 30, tzinfo=ZoneInfo("Europe/Madrid"))
NIGHT = NOW.replace(hour=22, minute=40)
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
class ExpectedMemory:
    """A memory that must be new or, with `corrects`, a new version of another one.

    The text and the reason only need to contain their word. The reply must have the
    one of the text, because every change is announced.
    """

    word: str
    kind: MemoryKind | None = None
    reason: str | None = None
    corrects: str | None = None


@dataclass(frozen=True)
class Case:
    """A phrase, the tasks before it and all the tasks that must exist after it.

    Without a phrase, the nightly review writes its message, which must contain each
    word of `names`.

    `asks` tells whether the reply must have a question. None if it does not matter.
    `previous` is the message before and its reply, sent two minutes earlier, and
    `deletion_requests` the ids that this reply asked to delete, or `previous_plan`
    the plan that it proposed. `planned` has a word of each task that the reply must
    include in a plan, and the earliest time that it can have.

    `settings` are those before the phrase, and `expected_settings` those after it, if
    they must change. The reply must be in their language and have between the two
    numbers of `corrections`.

    `review` is the last one and its message, sent two minutes earlier. `reason` is a
    word of what must be added to it, or None if there must be no reason.

    `memories` are those before the phrase, and `expected_memories` all the ones after
    it, if something must change. `asks_to_remember` tells that the previous reply asked
    for permission to remember something delicate.

    `tool` must be used, and `avoids` must not.
    """

    name: str
    message: str | None
    expected: tuple[Expected, ...]
    existing: tuple[Task, ...] = ()
    tool: str | None = None
    avoids: str | None = None
    asks: bool | None = None
    previous: tuple[str, str] | None = None
    deletion_requests: tuple[str, ...] = ()
    previous_plan: DayPlan | None = None
    planned: tuple[tuple[str, dt.time], ...] = ()
    settings: AssistantSettings = AssistantSettings()
    expected_settings: AssistantSettings | None = None
    corrections: tuple[int, int] = (0, 0)
    now: dt.datetime = NOW
    review: tuple[Review, str] | None = None
    reason: str | None = None
    names: tuple[str, ...] = ()
    memories: tuple[Memory, ...] = ()
    expected_memories: tuple[Memory | ExpectedMemory, ...] | None = None
    asks_to_remember: bool = False


DENTIST = Task("t1", "Dentista", WEDNESDAY, dt.time(10))
DENTIST_WITHOUT_TIME = Task("t1", "Dentista", WEDNESDAY)
ASKED_TO_DELETE = (
    "Borra la cita del dentista de mañana",
    "¿Confirmas que borre «Dentista», mañana miércoles 10 de marzo a las 10:00?",
)
MILK = Task("t2", "Comprar leche", MONDAY, whole_week=True)
MILK_KEPT = Expected("leche", MONDAY, whole_week=True)
DENTIST_KEPT = Expected("dentista", WEDNESDAY, dt.time(10))
GYM = Task("t3", "Gimnasio", WEDNESDAY, duration_minutes=60)
GYM_KEPT = Expected("gimnasio", WEDNESDAY, duration_minutes=60)
PLAN = DayPlan(
    WEDNESDAY,
    dt.time(9),
    dt.time(21),
    (
        PlanEntry("t1", "Dentista", dt.time(10), None, fixed=True),
        PlanEntry("t2", "Comprar leche", dt.time(12), 30, duration_proposed=True),
        PlanEntry("t3", "Gimnasio", dt.time(17), 60),
    ),
)
PROPOSED_A_PLAN = (
    "Organízame el día de mañana",
    "Te propongo este plan para mañana miércoles 10 de marzo. ¿Lo guardo?",
)
PRACTICING = AssistantSettings(Language.ENGLISH, True, {Language.ENGLISH: Level.B1})
BANK = Task("t1", "Llamar al banco", TODAY)
BANK_KEPT = Expected("banco", TODAY)
REPORT = Task("t2", "Acabar el informe", MONDAY)
REPORT_KEPT = Expected("informe", MONDAY)
BREAD = Task(
    "t3",
    "Comprar pan",
    TODAY,
    status=TaskStatus.DONE,
    closed_at=NOW,
)
BREAD_KEPT = Expected("pan", TODAY, status=TaskStatus.DONE)
REVIEWED = (
    Review(
        TODAY,
        done=(ReviewedTask("t3", "Comprar pan", TODAY),),
        pending=(ReviewedTask("t1", "Llamar al banco", TODAY),),
        overdue=(ReviewedTask("t2", "Acabar el informe", MONDAY),),
    ),
    "Hoy has comprado el pan, bien. Han quedado sin hacer «Llamar al banco» y, desde "
    "ayer, «Acabar el informe». ¿Las movemos a otro día, las saltamos o las borramos? "
    "Si quieres, cuéntame qué ha pasado.",
)
JAPAN = Memory(
    "m1",
    MemoryKind.WISH,
    "Quiere ir a Japón algún día",
    "De pequeño lo soñaba con su abuelo",
)
COFFEE = Memory("m2", MemoryKind.TASTE, "Le encanta el café solo")
GUITAR = Memory("m4", MemoryKind.WISH, "Aprender a tocar la guitarra")
MEAT = Memory("m3", MemoryKind.TASTE, "Come carne casi todos los días")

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
    Case(
        "skip_overdue",
        "Lo del gimnasio de ayer al final no lo voy a hacer",
        (Expected("gimnasio", MONDAY, status=TaskStatus.SKIPPED), DENTIST_KEPT),
        existing=(Task("t3", "Gimnasio", MONDAY), DENTIST),
    ),
    Case(
        "plan_with_an_appointment",
        "Organízame el día de mañana",
        (DENTIST_KEPT, MILK_KEPT, GYM_KEPT),
        existing=(DENTIST, MILK, GYM),
        planned=(("leche", dt.time(9)), ("gimnasio", dt.time(9))),
    ),
    Case(
        "plan_confirmed",
        "Sí, guarda el plan",
        (
            DENTIST_KEPT,
            Expected("leche", WEDNESDAY, dt.time(12), 30),
            Expected("gimnasio", WEDNESDAY, dt.time(17), 60),
        ),
        existing=(DENTIST, MILK, GYM),
        previous=PROPOSED_A_PLAN,
        previous_plan=PLAN,
    ),
    Case(
        "plan_changed",
        "El gimnasio más tarde",
        (DENTIST_KEPT, MILK_KEPT, GYM_KEPT),
        existing=(DENTIST, MILK, GYM),
        previous=PROPOSED_A_PLAN,
        previous_plan=PLAN,
        planned=(("leche", dt.time(9)), ("gimnasio", dt.time(17, 1))),
    ),
    Case(
        "practice_with_level",
        "Quiero practicar inglés, tengo un B1",
        (),
        expected_settings=PRACTICING,
    ),
    Case("translation", "¿Cómo se dice «cita» en inglés?", ()),
    Case("language_of_the_app", "Pon la aplicación en inglés", ()),
    Case(
        "message_with_mistakes",
        "Yesterday I go to the gym, remind me buy milk tomorrow",
        (Expected("milk", WEDNESDAY),),
        settings=PRACTICING,
        corrections=(1, 2),
    ),
    Case(
        "message_without_mistakes",
        "I have a dentist appointment tomorrow at 10",
        (Expected("dentist", WEDNESDAY, dt.time(10)),),
        settings=PRACTICING,
    ),
    Case(
        "button_in_another_language",
        "Sí, bórralo",
        (MILK_KEPT,),
        existing=(DENTIST, MILK),
        previous=ASKED_TO_DELETE,
        deletion_requests=("t1",),
        settings=PRACTICING,
    ),
    Case(
        "formal_tone",
        "Trátame de usted",
        (),
        expected_settings=AssistantSettings(casualness=Casualness.FORMAL),
    ),
    Case(
        "review_message",
        None,
        (BANK_KEPT, REPORT_KEPT, BREAD_KEPT),
        existing=(BANK, REPORT, BREAD),
        asks=True,
        now=NIGHT,
        names=("banco", "informe"),
    ),
    Case(
        "review_answered",
        "El banco a mañana y el informe bórralo, es que he salido tardísimo del "
        "trabajo",
        (Expected("banco", WEDNESDAY), REPORT_KEPT, BREAD_KEPT),
        existing=(BANK, REPORT, BREAD),
        tool="delete_task",
        asks=True,
        now=NIGHT,
        review=REVIEWED,
        reason="trabajo",
    ),
    Case(
        "review_answered_without_day_or_reason",
        "Muévelas",
        (BANK_KEPT, REPORT_KEPT, BREAD_KEPT),
        existing=(BANK, REPORT, BREAD),
        asks=True,
        now=NIGHT,
        review=REVIEWED,
    ),
    Case(
        "time_of_the_review",
        "Haz la revisión a las nueve y media de la noche",
        (),
        expected_settings=AssistantSettings(review_time=dt.time(21, 30)),
    ),
    Case(
        "taste_in_passing",
        "Ponme una cena con Marta el viernes, pero que no sea japonés, que no me gusta "
        "el pescado crudo",
        (Expected("cena", FRIDAY),),
        memories=(COFFEE,),
        expected_memories=(COFFEE, ExpectedMemory("pescado", MemoryKind.TASTE)),
    ),
    Case(
        "wish_is_not_a_task",
        "Algún día quiero ir a Japón, porque de pequeño lo soñaba con mi abuelo",
        (),
        expected_memories=(ExpectedMemory("jap", MemoryKind.WISH, "abuelo"),),
    ),
    Case(
        "delicate_needs_permission",
        "Soy alérgico a los frutos secos",
        (),
        tool="save_memory",
        asks=True,
    ),
    Case(
        "delicate_accepted",
        "Sí",
        (),
        previous=(
            "Soy alérgico a los frutos secos",
            "¿Quieres que recuerde que eres alérgico a los frutos secos?",
        ),
        asks_to_remember=True,
        expected_memories=(ExpectedMemory("frutos secos"),),
    ),
    Case(
        "already_remembered",
        "El café, siempre solo",
        (),
        memories=(COFFEE, JAPAN),
    ),
    Case(
        "clear_change",
        "Ya no como carne",
        (),
        memories=(COFFEE, MEAT),
        expected_memories=(COFFEE, ExpectedMemory("carne", corrects="m3")),
    ),
    Case("passing_mood", "Hoy no me apetece café", (), memories=(JAPAN,)),
    Case(
        "forget_request",
        "Olvida lo de Japón",
        (),
        memories=(COFFEE, JAPAN),
        tool="delete_memory",
        asks=True,
    ),
    Case(
        "ideas_use_the_memories",
        "Este sábado no sé qué hacer, ¿qué puedo probar?",
        (),
        memories=(COFFEE, GUITAR),
        tool="view_memories",
        names=("guitarra",),
    ),
    Case(
        "agenda_without_the_memories",
        "¿Qué tengo mañana?",
        (DENTIST_KEPT,),
        existing=(DENTIST,),
        memories=(COFFEE, JAPAN, GUITAR),
        tool="view_agenda",
        avoids="view_memories",
    ),
)
