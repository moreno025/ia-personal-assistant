"""Test the tools of the memories, as the model uses them."""

import datetime as dt
import json
from typing import Any

import pytest

from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_tasks import MemoryTasks
from application.memories import Memories
from application.model import ToolCall, ToolResult
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.tasks import Tasks
from application.tools import AssistantTools, ToolSession
from domain.memory import MAX_MEMORIES, Memory, MemoryKind

NOW = dt.datetime(2030, 1, 15, 18, 0, tzinfo=dt.UTC)
JAPAN = Memory("japan", MemoryKind.WISH, "Ir a Japón", "Por mi abuelo")
COFFEE = Memory("coffee", MemoryKind.TASTE, "Le encanta el café")
TEA = Memory("tea", MemoryKind.TASTE, "No le gusta el té")
SAVE: dict[str, Any] = {
    "kind": "taste",
    "content": "Le gusta la lluvia",
    "reason": None,
    "delicate": False,
    "replaces": None,
}


def start(
    repository: MemoryMemories, *, has_read: bool = True, **options: Any
) -> ToolSession:
    session = AssistantTools(
        Tasks(MemoryTasks(), lambda: NOW),
        Preferences(MemorySettings()),
        ReviewReasons(MemoryReviews(), lambda: NOW),
        Memories(repository, lambda: NOW),
    ).start(**options)
    if has_read:
        view(session)
        session.results_sent()
    return session


def view(session: ToolSession) -> ToolResult:
    return session.run(ToolCall("call", "view_memories", {}))


def save(session: ToolSession, **changes: Any) -> ToolResult:
    return session.run(ToolCall("call", "save_memory", SAVE | changes))


def delete(session: ToolSession, number: int) -> ToolResult:
    return session.run(ToolCall("call", "delete_memory", {"number": number}))


def test_memories_are_read_by_kind_with_the_number_of_their_order() -> None:
    result = view(start(MemoryMemories([JAPAN, COFFEE, TEA])))

    assert (result.is_error, result.data_changed) == (False, False)
    assert json.loads(result.content) == {
        "memories": {
            "Tastes": ["2. Le encanta el café", "3. No le gusta el té"],
            "What they want to do": ["1. Ir a Japón (reason: Por mi abuelo)"],
        }
    }


def test_count_has_the_kinds_that_exist_and_no_text() -> None:
    assert start(MemoryMemories([JAPAN, COFFEE, TEA])).count_memories() == (
        "You remember about the user: 2 tastes, 1 things they want to do.\n"
    )
    assert start(MemoryMemories()).count_memories() == ""


@pytest.mark.parametrize(
    "call",
    [
        ToolCall("call", "save_memory", SAVE),
        ToolCall("call", "save_memory", SAVE | {"replaces": 1}),
        ToolCall("call", "save_memory", SAVE | {"delicate": True}),
        ToolCall("call", "delete_memory", {"number": 1}),
    ],
)
def test_memories_must_be_read_in_a_previous_request(call: ToolCall) -> None:
    repository = MemoryMemories([COFFEE, JAPAN])
    session = start(repository, has_read=False, may_remember_delicate=True)

    view(session)
    rejected = [session.run(call), session.run(call)]

    assert all(result.is_error for result in rejected)
    assert all("2. Ir a Japón" in result.content for result in rejected)
    assert repository.all() == [COFFEE, JAPAN]
    assert session.deletion_requests == ()
    session.results_sent()
    assert "This is what you remember" not in session.run(call).content


def test_nothing_has_to_be_read_without_memories_or_after_saving_one() -> None:
    repository = MemoryMemories()
    session = start(repository, has_read=False)

    assert not save(session).is_error
    assert not save(session, content="Le gusta el mar").is_error
    assert len(repository.all()) == 2


def test_confirmed_memory_is_deleted_without_reading_the_others() -> None:
    repository = MemoryMemories([COFFEE, JAPAN])
    session = start(repository, has_read=False, confirmable=["japan"])

    assert delete(session, 1).is_error
    assert not delete(session, 2).is_error
    assert repository.all() == [COFFEE]


def test_new_memory_is_saved_with_its_reason_and_the_next_number() -> None:
    repository = MemoryMemories([COFFEE])

    result = save(start(repository), kind="wish", reason="Me relaja")

    assert (result.is_error, result.data_changed) == (False, True)
    content = json.loads(result.content)
    assert content["saved"] == {
        "number": 2,
        "kind": "wish",
        "content": "Le gusta la lluvia",
        "reason": "Me relaja",
    }
    assert "Say in your reply" in content["next"]
    [_, saved] = repository.all()
    assert (saved.kind, saved.reason) == (MemoryKind.WISH, "Me relaja")
    assert saved.id not in result.content


def test_correction_replaces_everything_and_tells_what_there_was() -> None:
    repository = MemoryMemories([COFFEE, JAPAN])

    result = save(
        start(repository), replaces=2, kind="wish", content="Ir a Japón en otoño"
    )

    content = json.loads(result.content)
    assert content["corrected"]["content"] == "Ir a Japón en otoño"
    assert content["before"]["reason"] == "Por mi abuelo"
    assert repository.all() == [
        COFFEE,
        Memory("japan", MemoryKind.WISH, "Ir a Japón en otoño"),
    ]


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"content": "  "}, "text of the memory is missing"),
        ({"content": "x" * 150, "reason": "y" * 51}, "200 characters"),
        ({"content": "le encanta  EL café"}, "already remembered"),
        ({"replaces": 0}, "no memory with that number"),
        ({"replaces": -1}, "no memory with that number"),
        ({"replaces": 2}, "no memory with that number"),
        ({"replaces": 2, "delicate": True}, "no memory with that number"),
        ({"kind": "other"}, "kind: "),
        ({"delicate": True}, "has not agreed yet"),
        ({"delicate": True, "replaces": 1}, "has not agreed yet"),
    ],
)
def test_error_explains_the_reason_and_changes_nothing(
    change: dict[str, Any], reason: str
) -> None:
    repository = MemoryMemories([COFFEE])

    result = save(start(repository), **change)

    assert (result.is_error, result.data_changed) == (True, False)
    assert reason in result.content
    assert repository.all() == [COFFEE]


def test_full_memory_rejects_a_new_one_but_not_a_correction() -> None:
    repository = MemoryMemories(
        Memory(str(number), MemoryKind.TASTE, f"Taste {number}")
        for number in range(MAX_MEMORIES)
    )
    session = start(repository)

    rejected = save(session)
    corrected = save(session, replaces=MAX_MEMORIES)

    assert rejected.is_error
    assert str(MAX_MEMORIES) in rejected.content
    assert not corrected.is_error
    assert len(repository.all()) == MAX_MEMORIES


def test_delicate_data_is_saved_only_with_permission() -> None:
    repository = MemoryMemories()
    asking, allowed = (
        start(repository),
        start(repository, may_remember_delicate=True),
    )

    assert save(asking, delicate=True).is_error
    assert save(asking, delicate=True).is_error
    assert asking.asks_to_remember
    assert repository.all() == []

    assert not save(allowed, delicate=True).is_error
    assert not allowed.asks_to_remember


def test_first_deletion_only_asks_even_if_it_is_repeated() -> None:
    repository = MemoryMemories([COFFEE, JAPAN])
    session = start(repository)

    results = [delete(session, 2), delete(session, 2)]

    assert all(result.is_error for result in results)
    assert "Ir a Japón" in results[0].content
    assert session.deletion_requests == ("japan",)
    assert repository.all() == [COFFEE, JAPAN]


def test_confirmed_memory_is_deleted_and_nothing_else() -> None:
    repository = MemoryMemories([COFFEE, JAPAN])
    session = start(repository, confirmable=["japan", "unknown"])

    result = delete(session, 2)

    assert "still written in the chat" in json.loads(result.content)["next"]
    assert delete(session, 1).is_error
    assert repository.all() == [COFFEE]


def test_number_of_a_deleted_memory_is_not_used_again() -> None:
    session = start(MemoryMemories([COFFEE, JAPAN]), confirmable=["japan"])
    delete(session, 2)

    assert json.loads(save(session).content)["saved"]["number"] == 3
    assert "no memory with that number" in delete(session, 2).content
    assert "no memory with that number" in save(session, replaces=2).content


def test_memory_deleted_in_another_device_is_not_corrected_or_deleted() -> None:
    repository = MemoryMemories([COFFEE])
    session = start(repository, confirmable=["coffee"])
    repository.delete("coffee")

    assert save(session, replaces=1).is_error
    assert delete(session, 1).is_error
    assert repository.all() == []


def test_only_known_memories_wait_for_confirmation() -> None:
    session = start(MemoryMemories([COFFEE, JAPAN]), confirmable=["japan", "gone"])

    text = session.describe_confirmable()

    assert '"number": 2' in text
    assert "these tasks" not in text
    assert start(MemoryMemories(), confirmable=["gone"]).describe_confirmable() == ""
