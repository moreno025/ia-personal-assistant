"""Test the endpoints of the settings without starting a server."""

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.inbound.http_settings import create_settings_router
from adapters.outbound.memory_settings import MemorySettings
from application.settings import Preferences
from application.storage import StorageUnavailableError
from domain.settings import AssistantSettings, Language, Level

DEFAULT = {
    "language": "es",
    "practice": False,
    "levels": {},
    "casualness": "buddy",
    "review_time": "22:30",
}


class BrokenSettings(MemorySettings):
    """Fail as if the database were not running."""

    def get(self) -> AssistantSettings | None:
        raise StorageUnavailableError("private cause")


def create_client(repository: MemorySettings) -> TestClient:
    app = FastAPI()
    app.include_router(create_settings_router(Preferences(repository)))
    return TestClient(app)


@pytest.fixture
def client() -> TestClient:
    return create_client(MemorySettings())


def test_first_use_has_the_default_values(client: TestClient) -> None:
    response = client.get("/settings")

    assert (response.status_code, response.json()) == (200, DEFAULT)


def test_only_what_is_sent_changes(client: TestClient) -> None:
    practice = {"language": "en", "practice": True, "level": "B1"}
    client.patch("/settings", json=practice)

    response = client.patch("/settings", json={"casualness": "formal"})

    expected = {
        "language": "en",
        "practice": True,
        "levels": {"en": "B1"},
        "casualness": "formal",
        "review_time": "22:30",
    }
    assert (response.status_code, response.json()) == (200, expected)
    assert client.get("/settings").json() == expected


def test_time_of_the_review_changes_alone(client: TestClient) -> None:
    response = client.patch("/settings", json={"review_time": "21:00"})

    expected = DEFAULT | {"review_time": "21:00"}
    assert (response.status_code, response.json()) == (200, expected)
    assert client.get("/settings").json() == expected


@pytest.mark.parametrize(
    "change",
    [
        {"language": "de"},
        {"language": "en", "level": "B3"},
        {"casualness": "rude"},
        {"casualness": "formal", "level": "B1"},
        {"casualness": "formal", "theme": "snow"},
        {"language": None},
        {"practice": None},
        {"review_time": "17:45"},
        {"review_time": "23:15"},
        {"review_time": "21:10"},
        {"review_time": "21:00:00"},
        {"review_time": None},
        {"casualness": "formal", "review_time": "00:00"},
    ],
)
def test_invalid_change_is_rejected_completely(
    client: TestClient, change: dict[str, Any]
) -> None:
    assert client.patch("/settings", json=change).status_code == 422
    assert client.get("/settings").json() == DEFAULT


def test_level_is_rejected_when_the_result_is_spanish() -> None:
    english = AssistantSettings(Language.ENGLISH, True, {Language.ENGLISH: Level.B2})
    repository = MemorySettings(english)

    response = create_client(repository).patch(
        "/settings", json={"language": "es", "level": "B1"}
    )

    assert response.status_code == 422
    assert repository.get() == english


def test_settings_are_unavailable_without_the_database() -> None:
    client = create_client(BrokenSettings())

    for response in (
        client.get("/settings"),
        client.patch("/settings", json={"casualness": "formal"}),
    ):
        assert response.status_code == 503
        assert response.json() == {"detail": "The settings are not available"}
