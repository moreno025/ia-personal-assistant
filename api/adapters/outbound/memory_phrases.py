"""Outbound adapter: the phrases of the user, without a database. For tests."""

import datetime as dt
from collections.abc import Iterable
from dataclasses import replace

from domain.phrase import Phrase


class MemoryPhrases:
    """Implement the PhraseRepository port with a dictionary."""

    def __init__(self, phrases: Iterable[Phrase] = ()) -> None:
        self._phrases = {phrase.id: phrase for phrase in phrases}

    def all(self) -> list[Phrase]:
        """Return every phrase, from oldest to newest."""
        return list(self._phrases.values())

    def add(self, phrase: Phrase) -> None:
        """Store a new phrase."""
        self._phrases[phrase.id] = phrase

    def replace(self, phrase: Phrase) -> bool:
        """Change both versions, but not the day. Return False if it does not exist."""
        stored = self._phrases.get(phrase.id)
        if stored is None:
            return False
        self._phrases[phrase.id] = replace(phrase, shown_on=stored.shown_on)
        return True

    def mark_shown(self, phrase_id: str, day: dt.date) -> bool:
        """Keep the day that a phrase is shown. Return False if it does not exist."""
        if phrase_id not in self._phrases:
            return False
        self._phrases[phrase_id] = replace(self._phrases[phrase_id], shown_on=day)
        return True

    def delete(self, phrase_id: str) -> bool:
        """Really delete a phrase. Return False if it does not exist."""
        return self._phrases.pop(phrase_id, None) is not None
