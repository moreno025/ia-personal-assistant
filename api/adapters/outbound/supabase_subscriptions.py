"""Outbound adapter: devices stored in Supabase."""

import datetime as dt
from uuid import UUID

from postgrest import SyncPostgrestClient
from pydantic import BaseModel

from adapters.outbound.supabase_client import storage_errors
from application.notifications import Subscription
from domain.device import Device, InterfaceLanguage

COLUMNS = "id,endpoint,p256dh,auth,language"


class SubscriptionRow(BaseModel):
    """A row of the table, with the names of its columns."""

    id: UUID
    endpoint: str
    p256dh: str
    auth: str
    language: InterfaceLanguage

    def to_subscription(self) -> Subscription:
        """Build the stored device."""
        device = Device(self.endpoint, self.p256dh, self.auth, self.language)
        return Subscription(str(self.id), device)


class SupabaseSubscriptions:
    """Implement the SubscriptionRepository port for one user.

    Nothing is filtered by the endpoint: filters travel in the URL, which is logged.
    """

    def __init__(self, client: SyncPostgrestClient, user_id: UUID) -> None:
        # The secret key ignores RLS: every request must filter by this user.
        self._client = client
        self._user_id = str(user_id)

    def all(self) -> list[Subscription]:
        """Return every device, in any order."""
        with storage_errors():
            response = (
                self._client.table("push_subscriptions")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .execute()
            )
        assert isinstance(response.data, list)
        return [
            SubscriptionRow.model_validate(row).to_subscription()
            for row in response.data
        ]

    def register(self, device: Device, notified_for: dt.date | None) -> None:
        """Add a device, or update the keys and the language of a known one.

        The first request only adds, and the second one does not send `notified_for`,
        so a known device keeps its own.
        """
        row = {
            "user_id": self._user_id,
            "endpoint": device.endpoint,
            "p256dh": device.p256dh,
            "auth": device.auth,
            "language": device.language.value,
        }
        day = notified_for and notified_for.isoformat()
        with storage_errors():
            self._client.table("push_subscriptions").upsert(
                row | {"notified_for": day},
                on_conflict="user_id,endpoint",
                ignore_duplicates=True,
            ).execute()
            self._client.table("push_subscriptions").upsert(
                row, on_conflict="user_id,endpoint"
            ).execute()

    def claim(self, subscription_id: str, day: dt.date) -> bool:
        """Reserve the notification of a day. Only the first claim returns True."""
        with storage_errors():
            response = (
                self._client.table("push_subscriptions")
                .update({"notified_for": day.isoformat()})
                .eq("user_id", self._user_id)
                .eq("id", subscription_id)
                .or_(f"notified_for.is.null,notified_for.lt.{day}")
                .execute()
            )
        return bool(response.data)

    def release(self, subscription_id: str, day: dt.date) -> None:
        """Undo the claim of a day, unless there is one of another day."""
        with storage_errors():
            (
                self._client.table("push_subscriptions")
                .update({"notified_for": None})
                .eq("user_id", self._user_id)
                .eq("id", subscription_id)
                .eq("notified_for", day.isoformat())
                .execute()
            )

    def remove(self, subscription_id: str) -> None:
        """Delete the device, if it exists."""
        with storage_errors():
            (
                self._client.table("push_subscriptions")
                .delete()
                .eq("user_id", self._user_id)
                .eq("id", subscription_id)
                .execute()
            )
