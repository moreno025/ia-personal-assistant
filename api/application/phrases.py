"""Use case of the phrases of the user and the port that stores them."""

import datetime as dt
from collections.abc import Callable, Iterable
from dataclasses import replace
from typing import Protocol, TypedDict, cast
from uuid import uuid4

from domain.phrase import (
    MAX_PHRASES,
    InvalidPhraseError,
    InvalidPhraseReason,
    Phrase,
    Wording,
    draw,
)


class PhraseNotFoundError(Exception):
    """There is no phrase with that id."""


class PhraseRepository(Protocol):
    """Port: any place that can store the phrases."""

    def all(self) -> list[Phrase]:
        """Return every phrase, from oldest to newest."""
        ...

    def add(self, phrase: Phrase) -> None:
        """Store a new phrase."""
        ...

    def replace(self, phrase: Phrase) -> bool:
        """Change both versions of the phrase with the same id, but not its day.

        Return False if it does not exist: a deleted phrase must not come back.
        """
        ...

    def mark_shown(self, phrase_id: str, day: dt.date) -> bool:
        """Keep the day that a phrase is shown. Return False if it does not exist."""
        ...

    def delete(self, phrase_id: str) -> bool:
        """Really delete a phrase. Return False if it does not exist."""
        ...


class WordingChanges(TypedDict, total=False):
    """What changes in one version. A missing key keeps the value."""

    text: str
    author: str | None
    work: str | None


class PhraseChanges(WordingChanges, total=False):
    """What changes in the original version and, in `english`, in the other one."""

    english: WordingChanges


class Phrases:
    """Read and change the phrases, and choose the one of each day."""

    def __init__(
        self, repository: PhraseRepository, now: Callable[[], dt.datetime]
    ) -> None:
        self._repository = repository
        self._now = now

    def all(self) -> list[Phrase]:
        """Return every phrase, from oldest to newest."""
        return self._repository.all()

    def add(
        self, text: str, author: str | None = None, work: str | None = None
    ) -> Phrase:
        """Add a phrase with one version, or raise InvalidPhraseError."""
        phrase = Phrase(str(uuid4()), Wording(text, author, work))
        known = self.all()
        _reject_repeated(phrase, known)
        if len(known) >= MAX_PHRASES:
            raise InvalidPhraseError(InvalidPhraseReason.FULL)
        self._repository.add(phrase)
        return phrase

    def correct(self, phrase_id: str, changes: PhraseChanges) -> Phrase:
        """Change one version or both, without mixing them.

        Raise PhraseNotFoundError or InvalidPhraseError if it is not possible.
        """
        known = {phrase.id: phrase for phrase in self.all()}
        if phrase_id not in known:
            raise _not_found()
        phrase = known.pop(phrase_id)
        original = cast(
            WordingChanges,
            {key: value for key, value in changes.items() if key != "english"},
        )
        corrected = replace(phrase, original=replace(phrase.original, **original))
        if "english" in changes:
            if phrase.english is None:
                raise InvalidPhraseError(InvalidPhraseReason.NO_ENGLISH)
            corrected = replace(
                corrected, english=replace(phrase.english, **changes["english"])
            )
        _reject_repeated(corrected, known.values())
        if not self._repository.replace(corrected):
            raise _not_found()
        return corrected

    def delete(self, phrase_id: str) -> None:
        """Really delete a phrase, or raise PhraseNotFoundError."""
        if not self._repository.delete(phrase_id):
            raise _not_found()

    def of_today(self) -> Phrase | None:
        """Return the phrase of today, and choose it if nobody has asked for it yet."""
        today = self._now().date()
        while True:
            phrases = self.all()
            for phrase in phrases:
                if phrase.shown_on == today:
                    return phrase
            drawn = draw(phrases, today)
            if drawn is None:
                return None
            if self._repository.mark_shown(drawn.id, today):
                return replace(drawn, shown_on=today)
            # Another device has just deleted it: draw again without it.


def _not_found() -> PhraseNotFoundError:
    return PhraseNotFoundError("There is no phrase with that id")


def _reject_repeated(phrase: Phrase, others: Iterable[Phrase]) -> None:
    if any(phrase.says_the_same_as(other) for other in others):
        raise InvalidPhraseError(InvalidPhraseReason.REPEATED)
