"""What the model reads about the memories, each one with a short number."""

from collections.abc import Sequence
from typing import Any

from application.memories import MemoryNotFoundError
from domain.memory import Memory, MemoryKind

HEADINGS = {
    MemoryKind.TASTE: "Tastes",
    MemoryKind.CONCERN: "Concerns",
    MemoryKind.WISH: "What they want to do",
    MemoryKind.ABOUT: "Other facts",
}
COUNTED = {
    MemoryKind.TASTE: "tastes",
    MemoryKind.CONCERN: "concerns",
    MemoryKind.WISH: "things they want to do",
    MemoryKind.ABOUT: "other facts",
}


class NumberedMemories:
    """The memories as they were when the message arrived, and what changed since.

    The number of a deleted memory is not used again.
    """

    def __init__(self, memories: Sequence[Memory]) -> None:
        self._memories: list[Memory | None] = list(memories)

    def find(self, number: int) -> Memory:
        """Return the memory with that number, or raise MemoryNotFoundError."""
        known = self._memories[number - 1] if self._is_known(number) else None
        if known is None:
            raise MemoryNotFoundError("There is no memory with that number")
        return known

    def id_of(self, number: int) -> str | None:
        """Return the identifier of the memory with that number, if it exists."""
        known = self._memories[number - 1] if self._is_known(number) else None
        return known.id if known else None

    def number_of(self, memory_id: str) -> int | None:
        """Return the number of a memory, or None if it does not exist."""
        for number, memory in enumerate(self._memories, start=1):
            if memory and memory.id == memory_id:
                return number
        return None

    def add(self, memory: Memory) -> int:
        """Give a number to a new memory."""
        self._memories.append(memory)
        return len(self._memories)

    def update(self, number: int, memory: Memory | None) -> None:
        """Replace the memory with that number, or remove it with None."""
        self._memories[number - 1] = memory

    @property
    def ids(self) -> set[str]:
        """Return the identifiers of all of them."""
        return {memory.id for memory in self._memories if memory}

    def count(self) -> str:
        """Write how many there are of each kind, or nothing if there are none."""
        kinds = [memory.kind for memory in self._memories if memory]
        found = ", ".join(
            f"{kinds.count(kind)} {name}"
            for kind, name in COUNTED.items()
            if kind in kinds
        )
        return found and f"You remember about the user: {found}.\n"

    def describe(self) -> dict[str, list[str]]:
        """Write all of them, by kind."""
        return {
            heading: lines
            for kind, heading in HEADINGS.items()
            if (
                lines := [
                    f"{number}. {memory.content}"
                    + (f" (reason: {memory.reason})" if memory.reason else "")
                    for number, memory in enumerate(self._memories, start=1)
                    if memory and memory.kind is kind
                ]
            )
        }

    def _is_known(self, number: int) -> bool:
        return 1 <= number <= len(self._memories)


def describe_memory(number: int, memory: Memory) -> dict[str, Any]:
    """Write a memory for the result of a tool, without its identifier."""
    return {
        "number": number,
        "kind": memory.kind.value,
        "content": memory.content,
        "reason": memory.reason,
    }
