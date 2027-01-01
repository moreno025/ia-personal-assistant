"""Test the rules of the memories and the use case that changes them."""

import datetime as dt

import pytest

from adapters.outbound.memory_memories import MemoryMemories
from application.memories import Memories, MemoryNotFoundError
from domain.memory import (
    MAX_MEMORIES,
    InvalidMemoryError,
    InvalidMemoryReason,
    Memory,
    MemoryKind,
)

NOW = dt.datetime(2030, 1, 15, 12, tzinfo=dt.UTC)


def memory(content: str, reason: str | None = None) -> Memory:
    return Memory("1", MemoryKind.TASTE, content, reason)


def memories(count: int = 0) -> Memories:
    known = [
        Memory(str(number), MemoryKind.TASTE, f"Taste {number}")
        for number in range(count)
    ]
    return Memories(MemoryMemories(known), lambda: NOW)


@pytest.mark.parametrize(("content", "reason"), [(200, 0), (150, 50), (1, 199)])
def test_longest_memory_is_accepted(content: int, reason: int) -> None:
    assert memory("x" * content, "y" * reason)


@pytest.mark.parametrize(("content", "reason"), [(201, 0), (150, 51), (1, 200)])
def test_longer_memory_is_rejected_with_the_limit(content: int, reason: int) -> None:
    with pytest.raises(InvalidMemoryError, match="200") as error:
        memory("x" * content, "y" * reason)
    assert error.value.reason is InvalidMemoryReason.TOO_LONG


@pytest.mark.parametrize("content", ["", "  \n\t "])
def test_blank_text_is_rejected_even_with_a_reason(content: str) -> None:
    with pytest.raises(InvalidMemoryError) as error:
        memory(content, "Because")
    assert error.value.reason is InvalidMemoryReason.BLANK


def test_texts_are_kept_in_one_line_and_a_blank_reason_is_none() -> None:
    tidy = memory(" Me encanta\n el  café ", "  ")

    assert (tidy.content, tidy.reason) == ("Me encanta el café", None)


def test_same_text_ignores_capital_letters_spaces_and_the_reason() -> None:
    coffee = memory("Me encanta  el CAFÉ", "Por el olor")

    assert coffee.says_the_same_as(memory(" me encanta el café"))
    assert not coffee.says_the_same_as(memory("Me encanta el té"))


def test_memory_50_is_saved_and_51_is_not() -> None:
    full = memories(MAX_MEMORIES - 1)
    full.add(MemoryKind.WISH, "Ir a Japón", "Lo soñaba de pequeño")
    before = full.all()

    with pytest.raises(InvalidMemoryError, match="50") as error:
        full.add(MemoryKind.WISH, "Tocar la guitarra")

    assert error.value.reason is InvalidMemoryReason.FULL
    assert len(before) == MAX_MEMORIES
    assert full.all() == before


@pytest.mark.parametrize("count", [1, MAX_MEMORIES])
def test_repeated_text_is_already_known_even_when_full(count: int) -> None:
    some = memories(count)

    with pytest.raises(InvalidMemoryError) as error:
        some.add(MemoryKind.ABOUT, "TASTE  0")

    assert error.value.reason is InvalidMemoryReason.REPEATED
    assert len(some.all()) == count


def test_correcting_is_possible_when_full_and_keeps_the_rest() -> None:
    full = memories(MAX_MEMORIES)
    full.correct("3", {"reason": "Because"})

    corrected = full.correct("3", {"content": "New taste"})

    assert corrected == Memory("3", MemoryKind.TASTE, "New taste", "Because")
    assert full.all()[3] == corrected
    assert len(full.all()) == MAX_MEMORIES


def test_reason_can_be_removed() -> None:
    some = memories(1)
    some.correct("0", {"reason": "Because"})

    assert some.correct("0", {"reason": None}).reason is None


def test_correction_can_change_capital_letters_but_not_repeat_another() -> None:
    some = memories(2)

    assert some.correct("0", {"content": "TASTE 0"}).content == "TASTE 0"
    with pytest.raises(InvalidMemoryError) as error:
        some.correct("0", {"content": "taste 1"})

    assert error.value.reason is InvalidMemoryReason.REPEATED
    assert some.all()[0].content == "TASTE 0"


def test_deleted_memory_does_not_come_back_when_correcting_it() -> None:
    some = memories(2)
    some.delete("0")

    with pytest.raises(MemoryNotFoundError):
        some.correct("0", {"content": "Back"})
    with pytest.raises(MemoryNotFoundError):
        some.delete("0")

    assert [known.id for known in some.all()] == ["1"]


def test_memory_deleted_while_it_is_corrected_does_not_come_back() -> None:
    class DeletedMeanwhile(MemoryMemories):
        def replace(self, memory: Memory, at: dt.datetime) -> bool:
            self.delete(memory.id)
            return super().replace(memory, at)

    some = Memories(DeletedMeanwhile([memory("Coffee")]), lambda: NOW)

    with pytest.raises(MemoryNotFoundError):
        some.correct("1", {"content": "Tea"})
    assert some.all() == []
