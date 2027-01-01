"""Outbound adapter: what is remembered of the user, without a database.

For tests and evals.
"""

import datetime as dt
from collections.abc import Iterable

from domain.memory import Memory


class MemoryMemories:
    """Implement the MemoryRepository port with a dictionary."""

    def __init__(self, memories: Iterable[Memory] = ()) -> None:
        self._memories = {memory.id: memory for memory in memories}

    def all(self) -> list[Memory]:
        """Return every memory, from oldest to newest."""
        return list(self._memories.values())

    def add(self, memory: Memory) -> None:
        """Store a new memory."""
        self._memories[memory.id] = memory

    def replace(self, memory: Memory, at: dt.datetime) -> bool:
        """Change the memory with the same id. Return False if it does not exist."""
        if memory.id not in self._memories:
            return False
        self._memories[memory.id] = memory
        return True

    def delete(self, memory_id: str) -> bool:
        """Really delete a memory. Return False if it does not exist."""
        return self._memories.pop(memory_id, None) is not None
