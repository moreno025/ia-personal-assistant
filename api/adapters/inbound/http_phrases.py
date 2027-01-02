"""HTTP adapter: the endpoints of the phrases and the one of today."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import NotRequired, TypedDict
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, with_config

from application.phrases import PhraseNotFoundError, Phrases
from application.storage import StorageUnavailableError
from domain.phrase import MAX_PHRASES, InvalidPhraseError, Phrase, Wording


@with_config(extra="forbid")
class NewPhrase(TypedDict):
    """Body of POST /phrases. It has only one version."""

    text: str
    author: NotRequired[str | None]
    work: NotRequired[str | None]


@with_config(extra="forbid")
class EnglishChange(TypedDict, total=False):
    """What changes in the English version."""

    text: str
    author: str | None
    work: str | None


@with_config(extra="forbid")
class PhraseChange(TypedDict, total=False):
    """Body of PATCH /phrases/{id}.

    What is not sent stays the same, and null removes the author or the work.
    """

    text: str
    author: str | None
    work: str | None
    english: EnglishChange


class WordingResponse(BaseModel):
    """One version of a phrase."""

    text: str
    author: str | None
    work: str | None


class PhraseResponse(WordingResponse):
    """A phrase as the user wrote it, with its English version if it has one."""

    id: str
    english: WordingResponse | None


class PhrasesResponse(BaseModel):
    """All the phrases, from newest to oldest, and how many there can be."""

    phrases: list[PhraseResponse]
    limit: int


class TodayResponse(BaseModel):
    """The phrase of today, or null if there are no phrases."""

    phrase: PhraseResponse | None


def create_phrases_router(phrases: Phrases) -> APIRouter:
    """Create the endpoints of the phrases, which do not check the session."""
    router = APIRouter()

    @router.get("/phrases")
    def read_phrases() -> PhrasesResponse:
        with _http_errors():
            return PhrasesResponse(
                phrases=[_to_response(phrase) for phrase in reversed(phrases.all())],
                limit=MAX_PHRASES,
            )

    @router.get("/phrases/today")
    def read_phrase_of_today() -> TodayResponse:
        """Return the phrase of today. The first request of the day chooses it."""
        with _http_errors():
            phrase = phrases.of_today()
            return TodayResponse(phrase=phrase and _to_response(phrase))

    @router.post("/phrases", status_code=201)
    def add_phrase(new: NewPhrase) -> PhraseResponse:
        with _http_errors():
            return _to_response(phrases.add(**new))

    @router.patch("/phrases/{phrase_id}")
    def correct_phrase(phrase_id: UUID, change: PhraseChange) -> PhraseResponse:
        """Change one version or both."""
        with _http_errors():
            return _to_response(phrases.correct(str(phrase_id), change))

    @router.delete("/phrases/{phrase_id}", status_code=204)
    def delete_phrase(phrase_id: UUID) -> None:
        """Really delete a phrase, with both versions."""
        with _http_errors():
            phrases.delete(str(phrase_id))

    return router


@contextmanager
def _http_errors() -> Iterator[None]:
    try:
        yield
    except InvalidPhraseError as error:
        raise HTTPException(422, {"code": error.reason.value}) from error
    except PhraseNotFoundError as error:
        raise HTTPException(404, "The phrase does not exist") from error
    except StorageUnavailableError as error:
        raise HTTPException(503, "The phrases are not available") from error


def _to_response(phrase: Phrase) -> PhraseResponse:
    english = phrase.english and _to_wording_response(phrase.english)
    return PhraseResponse(
        id=phrase.id,
        english=english,
        **_to_wording_response(phrase.original).model_dump(),
    )


def _to_wording_response(wording: Wording) -> WordingResponse:
    return WordingResponse.model_validate(wording, from_attributes=True)
