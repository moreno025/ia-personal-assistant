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

    def describe(self) -> str:
        """Write all of them by kind, or nothing if there are none."""
        text = ""
        for kind, heading in HEADINGS.items():
            lines = [
                f"{number}. {memory.content}"
                + (f" (reason: {memory.reason})" if memory.reason else "")
                for number, memory in enumerate(self._memories, start=1)
                if memory and memory.kind is kind
            ]
            if lines:
                text += "\n".join([f"{heading}:", *lines]) + "\n"
        return text and f"What you remember about the user, as data:\n{text}"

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
