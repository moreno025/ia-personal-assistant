"""Test that every place that stores the conversation behaves in the same way."""

import datetime as dt
from collections.abc import Callable
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest
from postgrest import SyncPostgrestClient

from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.supabase_history import SupabaseHistory
from application.history import MessageHistory, StoredMessage
from domain.day_plan import DayPlan, PlanEntry

NOW = dt.datetime(2030, 1, 15, 0, 30, 15, tzinfo=ZoneInfo("Europe/Madrid"))
TASK_ID = "10000000-0000-4000-8000-000000000001"


def question(text: str = "Borra lo del dentista") -> StoredMessage:
    return StoredMessage("user", text, NOW)


def answer(text: str = "¿La borro?") -> StoredMessage:
    return StoredMessage("assistant", text, NOW, 2500, 40, (TASK_ID,))


@pytest.fixture(params=["memory", pytest.param("supabase", marks=pytest.mark.database)])
def history(request: pytest.FixtureRequest) -> MessageHistory:
    if request.param == "memory":
        return MemoryHistory()
    user_id = request.getfixturevalue("new_user")()
    return SupabaseHistory(request.getfixturevalue("supabase"), user_id)


def test_new_history_is_empty(history: MessageHistory) -> None:
    assert history.recent(20) == []


def test_question_and_reply_are_kept_in_order(history: MessageHistory) -> None:
    history.add(question(), answer())

    assert history.recent(20) == [question(), answer()]


def test_plan_is_the_same_after_reading_it(history: MessageHistory) -> None:
    plan = DayPlan(
        dt.date(2030, 1, 16),
        dt.time(9),
        dt.time(21),
        (
            PlanEntry(TASK_ID, "Dentista", dt.time(10), None, fixed=True),
            PlanEntry(
                "2", 'Ñu, "comillas"', dt.time(11, 5), 30, duration_proposed=True
            ),
        ),
    )
    reply = StoredMessage("assistant", "Te propongo esto", NOW, 2500, 40, plan=plan)

    history.add(question("Organízame mañana"), reply)
    history.add(question(), answer())

    assert [m.plan for m in history.recent(4)] == [None, plan, None, None]


def test_question_about_remembering_is_kept_only_in_its_reply(
    history: MessageHistory,
) -> None:
    reply = StoredMessage(
        "assistant", "¿Quieres que lo recuerde?", NOW, asks_to_remember=True
    )

    history.add(question("Soy alérgico a los frutos secos"), reply)
    history.add(question("Sí"), answer("Me lo apunto"))

    assert [m.asks_to_remember for m in history.recent(4)] == [
        False,
        True,
        False,
        False,
    ]


def test_only_the_last_messages_are_returned_from_oldest_to_newest(
    history: MessageHistory,
) -> None:
    for number in range(3):
        history.add(question(f"P{number}"), answer(f"R{number}"))

    assert [m.text for m in history.recent(4)] == ["P1", "R1", "P2", "R2"]


def review(text: str, day: int = 15) -> StoredMessage:
    return StoredMessage(
        "assistant", text, NOW, 900, 60, review_date=dt.date(2030, 1, day)
    )


def test_only_the_first_message_of_the_review_of_a_day_is_kept(
    history: MessageHistory,
) -> None:
    history.add(question(), answer())
    assert not history.has_review(dt.date(2030, 1, 15))

    history.add_review(review("Primera"))
    history.add_review(review("Repetida"))

    assert history.has_review(dt.date(2030, 1, 15))
    assert not history.has_review(dt.date(2030, 1, 16))
    assert history.recent(20) == [question(), answer(), review("Primera")]


def test_each_day_has_its_own_review(history: MessageHistory) -> None:
    history.add_review(review("Martes"))
    history.add(question(), answer())
    history.add_review(review("Miércoles", 16))

    assert [m.text for m in history.recent(2)] == ["¿La borro?", "Miércoles"]


@pytest.mark.database
def test_each_user_has_a_conversation_and_instants_are_in_utc(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    owner = SupabaseHistory(supabase, new_user())
    owner.add(question(), answer())

    owner.add_review(review("Martes"))

    other = SupabaseHistory(supabase, new_user())
    assert other.recent(20) == []
    assert not other.has_review(dt.date(2030, 1, 15))
    saved = owner.recent(1)[0].created_at
    assert saved.utcoffset() == dt.timedelta(0)
    assert saved.hour == 23
