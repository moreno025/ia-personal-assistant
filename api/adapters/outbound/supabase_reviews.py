"""Outbound adapter: reviews stored in Supabase."""

import datetime as dt
from uuid import UUID

from postgrest import SyncPostgrestClient
from pydantic import TypeAdapter

from adapters.outbound.supabase_client import storage_errors
from domain.review import Review

COLUMNS = "date,done,pending,overdue,reasons"
REVIEW = TypeAdapter(Review)
REVIEWS = TypeAdapter(list[Review])


class SupabaseReviews:
    """Implement the ReviewRepository port for one user."""

    def __init__(self, client: SyncPostgrestClient, user_id: UUID) -> None:
        # The secret key ignores RLS: every request must filter by this user.
        self._client = client
        self._user_id = str(user_id)

    def get(self, day: dt.date) -> Review | None:
        """Return the review of a day, or None if there is none."""
        with storage_errors():
            response = (
                self._client.table("reviews")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .eq("date", day.isoformat())
                .execute()
            )
        return _first(response.data)

    def last(self) -> Review | None:
        """Return the review of the most recent day, or None if there is none."""
        with storage_errors():
            response = (
                self._client.table("reviews")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .order("date", desc=True)
                .limit(1)
                .execute()
            )
        return _first(response.data)

    def save(self, review: Review) -> Review:
        """Store the review, unless its day already has one, and return the stored."""
        row = REVIEW.dump_python(review, mode="json") | {"user_id": self._user_id}
        with storage_errors():
            self._client.table("reviews").upsert(
                row, on_conflict="user_id,date", ignore_duplicates=True
            ).execute()
        return self.get(review.date) or review

    def set_reasons(self, day: dt.date, reasons: str) -> None:
        """Replace the reasons of a review, and nothing else."""
        with storage_errors():
            (
                self._client.table("reviews")
                .update({"reasons": reasons})
                .eq("user_id", self._user_id)
                .eq("date", day.isoformat())
                .execute()
            )


def _first(rows: object) -> Review | None:
    reviews = REVIEWS.validate_python(rows)
    return reviews[0] if reviews else None
