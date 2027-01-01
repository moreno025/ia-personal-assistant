"""Outbound adapter: settings of the assistant stored in Supabase."""

import datetime as dt
from uuid import UUID

from postgrest import SyncPostgrestClient
from pydantic import BaseModel

from adapters.outbound.supabase_client import storage_errors
from domain.settings import AssistantSettings, Casualness, Language, Level

COLUMNS = "language,practice,levels,casualness,review_time"


class SettingsRow(BaseModel):
    """The row of the user, with the names of its columns."""

    language: Language
    practice: bool
    levels: dict[Language, Level]
    casualness: Casualness
    review_time: dt.time

    def to_settings(self) -> AssistantSettings:
        """Build the settings of the domain."""
        return AssistantSettings(
            language=self.language,
            practice=self.practice,
            levels=self.levels,
            casualness=self.casualness,
            review_time=self.review_time,
        )


class SupabaseSettings:
    """Implement the SettingsRepository port for one user."""

    def __init__(self, client: SyncPostgrestClient, user_id: UUID) -> None:
        # The secret key ignores RLS: every request must filter by this user.
        self._client = client
        self._user_id = str(user_id)

    def get(self) -> AssistantSettings | None:
        """Return the settings, or None if they have never been saved."""
        with storage_errors():
            response = (
                self._client.table("settings")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .execute()
            )
        assert isinstance(response.data, list)
        rows = [SettingsRow.model_validate(row) for row in response.data]
        return rows[0].to_settings() if rows else None

    def save(self, settings: AssistantSettings) -> None:
        """Replace all the settings, or add them the first time."""
        row = SettingsRow.model_validate(settings, from_attributes=True)
        with storage_errors():
            self._client.table("settings").upsert(
                row.model_dump(mode="json") | {"user_id": self._user_id}
            ).execute()
