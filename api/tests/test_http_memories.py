"""Test the endpoints of the memories without starting a server."""

import datetime as dt
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.inbound.http_memories import create_memories_router
from adapters.outbound.memory_memories import MemoryMemories
from application.memories import Memories
from application.storage import StorageUnavailableError
from domain.memory import Memory, MemoryKind

NOW = dt.datetime(2030, 1, 15, 12, tzinfo=dt.UTC)
JAPAN_ID = "10000000-0000-4000-8000-00000000000a"
COFFEE_ID = "10000000-0000-4000-8000-00000000000b"
UNKNOWN_ID = "10000000-0000-4000-8000-00000000000c"
JAPAN = Memory(JAPAN_ID, MemoryKind.WISH, "Ir a Japón", "Por mi abuelo")
COFFEE = Memory(COFFEE_ID, MemoryKind.TASTE, "Le encanta el café")
JAPAN_SENT = {
    "id": JAPAN_ID,
    "kind": "wish",
    "content": "Ir a Japón",
    "reason": "Por mi abuelo",
}
COFFEE_SENT = {
    "id": COFFEE_ID,
    "kind": "taste",
    "content": "Le encanta el café",
    "reason": None,
}


class BrokenMemories(MemoryMemories):
    """Fail as if the database were not running."""

    def all(self) -> list[Memory]:
        raise StorageUnavailableError("private cause")

    def delete(self, memory_id: str) -> bool:
        raise StorageUnavailableError("private cause")


def create_client(repository: MemoryMemories) -> TestClient:
    app = FastAPI()
    app.include_router(create_memories_router(Memories(repository, lambda: NOW)))
    return TestClient(app)


@pytest.fixture
def repository() -> MemoryMemories:
    return MemoryMemories([JAPAN, COFFEE])


@pytest.fixture
def client(repository: MemoryMemories) -> TestClient:
    return create_client(repository)


def test_all_are_read_from_oldest_to_newest_with_the_limit(client: TestClient) -> None:
    response = client.get("/memories")

    assert response.status_code == 200
    assert response.json() == {"memories": [JAPAN_SENT, COFFEE_SENT], "limit": 50}


def test_nothing_remembered_is_an_empty_list() -> None:
    response = create_client(MemoryMemories()).get("/memories")

    assert response.json() == {"memories": [], "limit": 50}


@pytest.mark.parametrize(
    "change",
    [
        {"content": "Ir a Japón en otoño"},
        {"kind": "about"},
        {"reason": None},
        {"content": "Ir a Corea", "kind": "concern", "reason": "Por trabajo"},
        {},
    ],
)
def test_only_what_is_sent_changes(client: TestClient, change: dict[str, Any]) -> None:
    response = client.patch(f"/memories/{JAPAN_ID}", json=change)

    corrected = JAPAN_SENT | change
    assert (response.status_code, response.json()) == (200, corrected)
    assert client.get("/memories").json()["memories"] == [corrected, COFFEE_SENT]


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"content": " \n "}, "blank"),
        ({"content": "x" * 188}, "too_long"),
        ({"reason": "x" * 191}, "too_long"),
        ({"content": "LE ENCANTA  el café"}, "repeated"),
    ],
)
def test_rule_that_is_not_met_has_its_code_and_changes_nothing(
    client: TestClient,
    repository: MemoryMemories,
    change: dict[str, Any],
    code: str,
) -> None:
    response = client.patch(f"/memories/{JAPAN_ID}", json=change)

    assert (response.status_code, response.json()) == (422, {"detail": {"code": code}})
    assert repository.all() == [JAPAN, COFFEE]


@pytest.mark.parametrize(
    "change",
    [
        {"kind": "other"},
        {"kind": None},
        {"content": None},
        {"content": "Té", "id": UNKNOWN_ID},
    ],
)
def test_invalid_body_is_rejected(
    client: TestClient, repository: MemoryMemories, change: dict[str, Any]
) -> None:
    assert client.patch(f"/memories/{JAPAN_ID}", json=change).status_code == 422
    assert repository.all() == [JAPAN, COFFEE]


def test_deleting_twice_and_correcting_afterwards_do_not_find_it(
    client: TestClient, repository: MemoryMemories
) -> None:
    path = f"/memories/{JAPAN_ID}"

    assert client.delete(path).status_code == 204
    assert client.delete(path).status_code == 404
    assert client.patch(path, json={"content": "Ir a Japón"}).status_code == 404
    assert repository.all() == [COFFEE]


def test_invalid_identifier_does_not_reach_the_database() -> None:
    client = create_client(BrokenMemories())

    assert client.delete("/memories/other").status_code == 422
    assert client.patch("/memories/other", json={}).status_code == 422


def test_memories_are_unavailable_without_the_database() -> None:
    client = create_client(BrokenMemories())

    for response in (
        client.get("/memories"),
        client.patch(f"/memories/{JAPAN_ID}", json={"content": "Té"}),
        client.delete(f"/memories/{JAPAN_ID}"),
    ):
        assert response.status_code == 503
        assert response.json() == {"detail": "The memories are not available"}
