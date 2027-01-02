"""Use case of what the assistant remembers and the port that stores it."""

import datetime as dt
from collections.abc import Callable, Iterable
from dataclasses import replace
from typing import Protocol, TypedDict
from uuid import uuid4

from domain.memory import (
    MAX_MEMORIES,
    InvalidMemoryError,
    InvalidMemoryReason,
    Memory,
    MemoryKind,
)


class MemoryNotFoundError(Exception):
    """There is no memory with that id."""


class MemoryRepository(Protocol):
    """Port: any place that can store the memories."""

    def all(self) -> list[Memory]:
        """Return every memory, from oldest to newest."""
        ...

    def add(self, memory: Memory) -> None:
        """Store a new memory."""
        ...

    def replace(self, memory: Memory, at: dt.datetime) -> bool:
        """Change the memory with the same id and keep when it happened.

        Return False if it does not exist: a deleted memory must not come back.
        """
        ...

    def delete(self, memory_id: str) -> bool:
        """Really delete a memory. Return False if it does not exist."""
        ...


class MemoryChanges(TypedDict, total=False):
    """What changes in a memory. A missing key keeps the value."""

    kind: MemoryKind
    content: str
    reason: str | None


class Memories:
    """Read and change what is remembered, by talking or from the web app."""

    def __init__(
        self, repository: MemoryRepository, now: Callable[[], dt.datetime]
    ) -> None:
        self._repository = repository
        self._now = now

    def all(self) -> list[Memory]:
        """Return every memory, from oldest to newest."""
        return self._repository.all()

    def add(self, kind: MemoryKind, content: str, reason: str | None = None) -> Memory:
        """Remember something new, or raise InvalidMemoryError."""
        memory = Memory(str(uuid4()), kind, content, reason)
        known = self.all()
        _reject_repeated(memory, known)
        if len(known) >= MAX_MEMORIES:
            raise InvalidMemoryError(
                InvalidMemoryReason.FULL,
                f"There are already {MAX_MEMORIES} memories, which is the maximum",
            )
        self._repository.add(memory)
        return memory

    def correct(self, memory_id: str, changes: MemoryChanges) -> Memory:
        """Change a memory without keeping the previous text.

        Raise MemoryNotFoundError or InvalidMemoryError if it is not possible.
        """
        known = {memory.id: memory for memory in self.all()}
        if memory_id not in known:
            raise _not_found()
        corrected = replace(known.pop(memory_id), **changes)
        _reject_repeated(corrected, known.values())
        if not self._repository.replace(corrected, self._now()):
            raise _not_found()
        return corrected

    def delete(self, memory_id: str) -> None:
        """Really delete a memory, or raise MemoryNotFoundError."""
        if not self._repository.delete(memory_id):
            raise _not_found()


def _not_found() -> MemoryNotFoundError:
    return MemoryNotFoundError("There is no memory with that id")


def _reject_repeated(memory: Memory, others: Iterable[Memory]) -> None:
    if any(memory.says_the_same_as(other) for other in others):
        raise InvalidMemoryError(
            InvalidMemoryReason.REPEATED, "That is already remembered"
        )
