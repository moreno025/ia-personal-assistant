"""Test the endpoints of the phrases without starting a server."""

import datetime as dt
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.inbound.http_phrases import create_phrases_router
from adapters.outbound.memory_phrases import MemoryPhrases
from application.phrases import Phrases
from application.storage import StorageUnavailableError
from domain.phrase import MAX_PHRASES, Phrase, Wording

NOW = dt.datetime(2030, 1, 15, 12, tzinfo=dt.UTC)
BOTH_ID = "10000000-0000-4000-8000-00000000000a"
SHORT_ID = "10000000-0000-4000-8000-00000000000b"
BOTH = Phrase(
    BOTH_ID, Wording("Una frase", "Ana", "Obra"), Wording("A phrase", "Ana", "Work")
)
SHORT = Phrase(SHORT_ID, Wording("Otra frase"))
ENGLISH_SENT = {"text": "A phrase", "author": "Ana", "work": "Work"}
BOTH_SENT = {
    "id": BOTH_ID,
    "text": "Una frase",
    "author": "Ana",
    "work": "Obra",
    "english": ENGLISH_SENT,
}
SHORT_SENT = {
    "id": SHORT_ID,
    "text": "Otra frase",
    "author": None,
    "work": None,
    "english": None,
}


class BrokenPhrases(MemoryPhrases):
    """Fail as if the database were not running."""

    def all(self) -> list[Phrase]:
        raise StorageUnavailableError("private cause")

    def delete(self, phrase_id: str) -> bool:
        raise StorageUnavailableError("private cause")


def create_client(repository: MemoryPhrases) -> TestClient:
    app = FastAPI()
    app.include_router(create_phrases_router(Phrases(repository, lambda: NOW)))
    return TestClient(app)


@pytest.fixture
def repository() -> MemoryPhrases:
    return MemoryPhrases([BOTH, SHORT])


@pytest.fixture
def client(repository: MemoryPhrases) -> TestClient:
    return create_client(repository)


def test_all_are_read_from_newest_to_oldest_with_the_limit(client: TestClient) -> None:
    response = client.get("/phrases")

    assert response.status_code == 200
    assert response.json() == {"phrases": [SHORT_SENT, BOTH_SENT], "limit": 500}


@pytest.mark.parametrize(
    ("body", "author", "work"),
    [
        ({}, None, None),
        ({"author": None, "work": " "}, None, None),
        ({"author": "Blas", "work": "Libro"}, "Blas", "Libro"),
    ],
)
def test_added_phrase_is_the_first_one(
    client: TestClient, body: dict[str, Any], author: str | None, work: str | None
) -> None:
    response = client.post("/phrases", json={"text": " «Nueva  frase» ", **body})

    added = response.json()
    assert response.status_code == 201
    assert added == {
        "id": added["id"],
        "text": "Nueva frase",
        "author": author,
        "work": work,
        "english": None,
    }
    assert client.get("/phrases").json()["phrases"] == [added, SHORT_SENT, BOTH_SENT]


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"text": "Corregida"}, {"text": "Corregida"}),
        ({"author": None, "work": None}, {"author": None, "work": None}),
        (
            {"english": {"text": "Corrected"}},
            {"english": ENGLISH_SENT | {"text": "Corrected"}},
        ),
        (
            {"work": "Libro", "english": {"author": None}},
            {"work": "Libro", "english": ENGLISH_SENT | {"author": None}},
        ),
        ({}, {}),
    ],
)
def test_only_what_is_sent_changes(
    client: TestClient, change: dict[str, Any], expected: dict[str, Any]
) -> None:
    response = client.patch(f"/phrases/{BOTH_ID}", json=change)

    corrected = BOTH_SENT | expected
    assert (response.status_code, response.json()) == (200, corrected)
    assert client.get("/phrases").json()["phrases"] == [SHORT_SENT, corrected]


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({"text": " \n "}, "blank"),
        ({"text": "x" * 161}, "too_long"),
        ({"text": "x", "author": "x" * 61}, "too_long"),
        ({"text": "x", "work": "x" * 101}, "too_long"),
        ({"text": "UNA  frase"}, "repeated"),
    ],
)
def test_rule_that_is_not_met_has_its_code_and_changes_nothing(
    client: TestClient, repository: MemoryPhrases, body: dict[str, Any], code: str
) -> None:
    for response in (
        client.post("/phrases", json=body),
        client.patch(f"/phrases/{SHORT_ID}", json=body),
    ):
        assert response.status_code == 422
        assert response.json() == {"detail": {"code": code}}
    assert repository.all() == [BOTH, SHORT]


def test_english_version_has_the_same_limits_and_cannot_be_added(
    client: TestClient, repository: MemoryPhrases
) -> None:
    for phrase_id, english, code in (
        (BOTH_ID, {"text": " "}, "blank"),
        (BOTH_ID, {"author": "x" * 61}, "too_long"),
        (SHORT_ID, {"text": "Another phrase"}, "no_english"),
    ):
        response = client.patch(f"/phrases/{phrase_id}", json={"english": english})
        assert response.status_code == 422
        assert response.json() == {"detail": {"code": code}}
    assert repository.all() == [BOTH, SHORT]


def test_full_list_has_its_code() -> None:
    client = create_client(
        MemoryPhrases(
            Phrase(str(number), Wording(f"Phrase {number}"))
            for number in range(MAX_PHRASES)
        )
    )

    response = client.post("/phrases", json={"text": "One more"})

    assert response.status_code == 422
    assert response.json() == {"detail": {"code": "full"}}


@pytest.mark.parametrize(
    "body",
    [
        {"text": None},
        {"text": "Nueva", "shown_on": "2030-01-15"},
        {"text": "Nueva", "english": None},
        {"text": "Nueva", "english": {"text": "New", "other": "x"}},
    ],
)
def test_invalid_body_is_rejected(
    client: TestClient, repository: MemoryPhrases, body: dict[str, Any]
) -> None:
    assert client.post("/phrases", json=body).status_code == 422
    assert client.patch(f"/phrases/{BOTH_ID}", json=body).status_code == 422
    assert repository.all() == [BOTH, SHORT]


def test_new_phrase_needs_a_text_and_has_one_version(client: TestClient) -> None:
    assert client.post("/phrases", json={"author": "Ana"}).status_code == 422
    body = {"text": "Nueva", "english": {"text": "New"}}
    assert client.post("/phrases", json=body).status_code == 422


def test_deleting_twice_and_correcting_afterwards_do_not_find_it(
    client: TestClient, repository: MemoryPhrases
) -> None:
    path = f"/phrases/{BOTH_ID}"

    assert client.delete(path).status_code == 204
    assert client.delete(path).status_code == 404
    assert client.patch(path, json={"text": "Una frase"}).status_code == 404
    assert repository.all() == [SHORT]


def test_phrase_of_today_is_the_same_in_every_request(
    client: TestClient, repository: MemoryPhrases
) -> None:
    first, second = client.get("/phrases/today"), client.get("/phrases/today")

    assert first.status_code == 200
    assert first.json() == second.json()
    assert first.json()["phrase"] in (BOTH_SENT, SHORT_SENT)
    [shown] = [phrase for phrase in repository.all() if phrase.shown_on]
    assert (shown.id, shown.shown_on) == (first.json()["phrase"]["id"], NOW.date())


def test_day_without_phrases_is_not_an_error() -> None:
    response = create_client(MemoryPhrases()).get("/phrases/today")

    assert (response.status_code, response.json()) == (200, {"phrase": None})


def test_invalid_identifier_does_not_reach_the_database() -> None:
    client = create_client(BrokenPhrases())

    assert client.delete("/phrases/other").status_code == 422
    assert client.patch("/phrases/other", json={}).status_code == 422


def test_phrases_are_unavailable_without_the_database() -> None:
    client = create_client(BrokenPhrases())

    for response in (
        client.get("/phrases"),
        client.get("/phrases/today"),
        client.post("/phrases", json={"text": "Nueva"}),
        client.patch(f"/phrases/{BOTH_ID}", json={"text": "Nueva"}),
        client.delete(f"/phrases/{BOTH_ID}"),
    ):
        assert response.status_code == 503
        assert response.json() == {"detail": "The phrases are not available"}
