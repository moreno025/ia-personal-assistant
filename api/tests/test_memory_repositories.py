"""Test that every place that stores the memories behaves in the same way."""

import datetime as dt
from collections.abc import Callable
from dataclasses import replace
from uuid import UUID

import pytest
from postgrest import SyncPostgrestClient

from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.supabase_memories import SupabaseMemories
from application.memories import MemoryRepository
from domain.memory import Memory, MemoryKind

NOW = dt.datetime(2030, 1, 15, 12, tzinfo=dt.UTC)
JAPAN = Memory(
    "f0000000-0000-4000-8000-000000000001",
    MemoryKind.WISH,
    'Ir a "Japón", 100%',
    "De pequeño lo soñaba con mi abuelo",
)
COFFEE = Memory(
    "10000000-0000-4000-8000-000000000002", MemoryKind.TASTE, "Le encanta el café"
)


@pytest.fixture(params=["memory", pytest.param("supabase", marks=pytest.mark.database)])
def memories(request: pytest.FixtureRequest) -> MemoryRepository:
    if request.param == "memory":
        return MemoryMemories()
    user_id = request.getfixturevalue("new_user")()
    return SupabaseMemories(request.getfixturevalue("supabase"), user_id)


def test_nothing_is_remembered_at_first(memories: MemoryRepository) -> None:
    assert memories.all() == []


def test_every_value_is_kept_from_oldest_to_newest(memories: MemoryRepository) -> None:
    memories.add(JAPAN)
    memories.add(COFFEE)

    assert memories.all() == [JAPAN, COFFEE]


@pytest.mark.parametrize("kind", MemoryKind)
def test_every_kind_is_accepted(memories: MemoryRepository, kind: MemoryKind) -> None:
    memories.add(replace(COFFEE, kind=kind))

    assert memories.all()[0].kind is kind


def test_replacing_changes_everything_and_keeps_the_order(
    memories: MemoryRepository,
) -> None:
    memories.add(JAPAN)
    memories.add(COFFEE)
    changed = Memory(JAPAN.id, MemoryKind.ABOUT, "Ya ha ido a Japón")

    assert memories.replace(changed, NOW)

    assert memories.all() == [changed, COFFEE]


def test_deleted_memory_is_gone_and_replacing_does_not_bring_it_back(
    memories: MemoryRepository,
) -> None:
    memories.add(JAPAN)
    memories.add(COFFEE)

    assert memories.delete(JAPAN.id)
    assert not memories.delete(JAPAN.id)
    assert not memories.replace(JAPAN, NOW)

    assert memories.all() == [COFFEE]


@pytest.mark.database
def test_deleted_memory_leaves_no_row(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    user_id = new_user()
    memories = SupabaseMemories(supabase, user_id)
    memories.add(JAPAN)
    memories.delete(JAPAN.id)

    rows = supabase.table("memories").select("*").eq("user_id", str(user_id)).execute()

    assert rows.data == []


@pytest.mark.database
def test_memories_of_another_user_are_not_read_changed_or_deleted(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    owner = SupabaseMemories(supabase, new_user())
    other = SupabaseMemories(supabase, new_user())
    owner.add(JAPAN)

    assert other.all() == []
    assert not other.replace(replace(JAPAN, content="Changed"), NOW)
    assert not other.delete(JAPAN.id)
    other.add(replace(JAPAN, content="Same id"))

    assert owner.all() == [JAPAN]
