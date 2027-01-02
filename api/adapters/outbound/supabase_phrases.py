"""Outbound adapter: the phrases of the user, stored in Supabase."""

import datetime as dt
from uuid import UUID

from postgrest import SyncPostgrestClient
from pydantic import BaseModel

from adapters.outbound.supabase_client import storage_errors
from domain.phrase import Phrase, Wording

COLUMNS = "id,text,author,work,text_en,author_en,work_en,shown_on"


class PhraseRow(BaseModel):
    """A row of the table, with the names of its columns."""

    id: UUID
    text: str
    author: str | None
    work: str | None
    text_en: str | None
    author_en: str | None
    work_en: str | None
    shown_on: dt.date | None

    def to_phrase(self) -> Phrase:
        """Build the phrase of the domain."""
        english = (
            None
            if self.text_en is None
            else Wording(self.text_en, self.author_en, self.work_en)
        )
        original = Wording(self.text, self.author, self.work)
        return Phrase(str(self.id), original, english, self.shown_on)


class SupabasePhrases:
    """Implement the PhraseRepository port for the phrases of one user."""

    def __init__(self, client: SyncPostgrestClient, user_id: UUID) -> None:
        # The secret key ignores RLS: every request must filter by this user.
        self._client = client
        self._user_id = str(user_id)

    def all(self) -> list[Phrase]:
        """Return every phrase, from oldest to newest."""
        with storage_errors():
            response = (
                self._client.table("phrases")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .order("created_at")
                .order("id")
                .execute()
            )
        assert isinstance(response.data, list)
        return [PhraseRow.model_validate(row).to_phrase() for row in response.data]

    def add(self, phrase: Phrase) -> None:
        """Store a new phrase."""
        row = {
            "id": phrase.id,
            "user_id": self._user_id,
            "shown_on": phrase.shown_on and phrase.shown_on.isoformat(),
            **_texts_of(phrase),
        }
        with storage_errors():
            self._client.table("phrases").insert(row).execute()

    def replace(self, phrase: Phrase) -> bool:
        """Change both versions, but not the day. Return False if it does not exist."""
        return self._update(phrase.id, _texts_of(phrase))

    def mark_shown(self, phrase_id: str, day: dt.date) -> bool:
        """Keep the day that a phrase is shown. Return False if it does not exist."""
        return self._update(phrase_id, {"shown_on": day.isoformat()})

    def delete(self, phrase_id: str) -> bool:
        """Really delete a phrase. Return False if it does not exist."""
        with storage_errors():
            response = (
                self._client.table("phrases")
                .delete()
                .eq("user_id", self._user_id)
                .eq("id", phrase_id)
                .execute()
            )
        return bool(response.data)

    def _update(self, phrase_id: str, change: dict[str, str | None]) -> bool:
        with storage_errors():
            response = (
                self._client.table("phrases")
                .update(change)
                .eq("user_id", self._user_id)
                .eq("id", phrase_id)
                .execute()
            )
        return bool(response.data)


def _texts_of(phrase: Phrase) -> dict[str, str | None]:
    original, english = phrase.original, phrase.english
    return {
        "text": original.text,
        "author": original.author,
        "work": original.work,
        "text_en": english.text if english else None,
        "author_en": english.author if english else None,
        "work_en": english.work if english else None,
    }
