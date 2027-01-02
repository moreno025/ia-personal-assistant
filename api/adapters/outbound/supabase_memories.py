"""Outbound adapter: what is remembered of the user, stored in Supabase."""

import datetime as dt
from uuid import UUID

from postgrest import SyncPostgrestClient
from pydantic import BaseModel

from adapters.outbound.supabase_client import storage_errors
from domain.memory import Memory, MemoryKind

COLUMNS = "id,kind,content,reason"


class MemoryRow(BaseModel):
    """A row of the table, with the names of its columns."""

    id: UUID
    kind: MemoryKind
    content: str
    reason: str | None

    def to_memory(self) -> Memory:
        """Build the memory of the domain."""
        return Memory(str(self.id), self.kind, self.content, self.reason)


class SupabaseMemories:
    """Implement the MemoryRepository port for the memories of one user."""

    def __init__(self, client: SyncPostgrestClient, user_id: UUID) -> None:
        # The secret key ignores RLS: every request must filter by this user.
        self._client = client
        self._user_id = str(user_id)

    def all(self) -> list[Memory]:
        """Return every memory, from oldest to newest."""
        with storage_errors():
            response = (
                self._client.table("memories")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .order("created_at")
                .order("id")
                .execute()
            )
        assert isinstance(response.data, list)
        return [MemoryRow.model_validate(row).to_memory() for row in response.data]

    def add(self, memory: Memory) -> None:
        """Store a new memory."""
        row = {
            "id": memory.id,
            "user_id": self._user_id,
            "kind": memory.kind.value,
            "content": memory.content,
            "reason": memory.reason,
        }
        with storage_errors():
            self._client.table("memories").insert(row).execute()

    def replace(self, memory: Memory, at: dt.datetime) -> bool:
        """Change the memory with the same id. Return False if it does not exist."""
        change = {
            "kind": memory.kind.value,
            "content": memory.content,
            "reason": memory.reason,
            "updated_at": at.isoformat(),
        }
        with storage_errors():
            response = (
                self._client.table("memories")
                .update(change)
                .eq("user_id", self._user_id)
                .eq("id", memory.id)
                .execute()
            )
        return bool(response.data)

    def delete(self, memory_id: str) -> bool:
        """Really delete a memory. Return False if it does not exist."""
        with storage_errors():
            response = (
                self._client.table("memories")
                .delete()
                .eq("user_id", self._user_id)
                .eq("id", memory_id)
                .execute()
            )
        return bool(response.data)
