"""HTTP adapter: the endpoints that read and change what is remembered."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import TypedDict
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, with_config

from application.memories import Memories, MemoryNotFoundError
from application.storage import StorageUnavailableError
from domain.memory import MAX_MEMORIES, InvalidMemoryError, Memory, MemoryKind


@with_config(extra="forbid")
class MemoryChange(TypedDict, total=False):
    """Body of PATCH /memories/{id}.

    What is not sent stays the same, and null removes the reason.
    """

    kind: MemoryKind
    content: str
    reason: str | None


class MemoryResponse(BaseModel):
    """Something that is remembered, as the user sees it."""

    id: str
    kind: MemoryKind
    content: str
    reason: str | None


class MemoriesResponse(BaseModel):
    """All the memories, from oldest to newest, and how many there can be."""

    memories: list[MemoryResponse]
    limit: int


def create_memories_router(memories: Memories) -> APIRouter:
    """Create the endpoints of the memories, which do not check the session."""
    router = APIRouter()

    @router.get("/memories")
    def read_memories() -> MemoriesResponse:
        with _http_errors():
            return MemoriesResponse(
                memories=[_to_response(memory) for memory in memories.all()],
                limit=MAX_MEMORIES,
            )

    @router.patch("/memories/{memory_id}")
    def correct_memory(memory_id: UUID, change: MemoryChange) -> MemoryResponse:
        """Change a memory, without keeping the previous text."""
        with _http_errors():
            return _to_response(memories.correct(str(memory_id), change))

    @router.delete("/memories/{memory_id}", status_code=204)
    def delete_memory(memory_id: UUID) -> None:
        """Really delete a memory."""
        with _http_errors():
            memories.delete(str(memory_id))

    return router


@contextmanager
def _http_errors() -> Iterator[None]:
    try:
        yield
    except InvalidMemoryError as error:
        raise HTTPException(422, {"code": error.reason.value}) from error
    except MemoryNotFoundError as error:
        raise HTTPException(404, "The memory does not exist") from error
    except StorageUnavailableError as error:
        raise HTTPException(503, "The memories are not available") from error


def _to_response(memory: Memory) -> MemoryResponse:
    return MemoryResponse.model_validate(memory, from_attributes=True)
