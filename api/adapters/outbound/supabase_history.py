"""Outbound adapter: conversation stored in Supabase."""

import datetime as dt
from typing import Any, Literal
from uuid import UUID

from postgrest import SyncPostgrestClient
from pydantic import BaseModel, TypeAdapter

from adapters.outbound.supabase_client import storage_errors
from application.history import StoredMessage
from domain.day_plan import DayPlan

COLUMNS = (
    "role,content,created_at,input_tokens,output_tokens,deletion_requests,plan,"
    "review_date,asks_to_remember"
)
PLAN = TypeAdapter(DayPlan | None)


class MessageRow(BaseModel):
    """A row of the table, with the names of its columns."""

    role: Literal["user", "assistant"]
    content: str
    created_at: dt.datetime
    input_tokens: int | None
    output_tokens: int | None
    deletion_requests: list[UUID]
    plan: DayPlan | None
    review_date: dt.date | None
    asks_to_remember: bool


class SupabaseHistory:
    """Implement the MessageHistory port for the conversation of one user."""

    def __init__(self, client: SyncPostgrestClient, user_id: UUID) -> None:
        # The secret key ignores RLS: every request must filter by this user.
        self._client = client
        self._user_id = str(user_id)

    def recent(self, limit: int) -> list[StoredMessage]:
        """Return the last messages, from oldest to newest."""
        with storage_errors():
            response = (
                self._client.table("messages")
                .select(COLUMNS)
                .eq("user_id", self._user_id)
                .order("id", desc=True)
                .limit(limit)
                .execute()
            )
        assert isinstance(response.data, list)
        return [
            _to_message(MessageRow.model_validate(row))
            for row in reversed(response.data)
        ]

    def add(self, question: StoredMessage, reply: StoredMessage) -> None:
        """Store a question and its reply in one request: both or neither."""
        rows = [self._to_row(question), self._to_row(reply)]
        with storage_errors():
            self._client.table("messages").insert(rows).execute()

    def add_review(self, message: StoredMessage) -> None:
        """Store the message of a review, unless its day already has one."""
        with storage_errors():
            self._client.table("messages").upsert(
                self._to_row(message),
                on_conflict="user_id,review_date",
                ignore_duplicates=True,
            ).execute()

    def has_review(self, day: dt.date) -> bool:
        """Tell whether the message of the review of a day is stored."""
        with storage_errors():
            response = (
                self._client.table("messages")
                .select("review_date")
                .eq("user_id", self._user_id)
                .eq("review_date", day.isoformat())
                .execute()
            )
        return bool(response.data)

    def _to_row(self, message: StoredMessage) -> dict[str, Any]:
        return {
            "user_id": self._user_id,
            "role": message.role,
            "content": message.text,
            "created_at": message.created_at.astimezone(dt.UTC).isoformat(),
            "input_tokens": message.input_tokens,
            "output_tokens": message.output_tokens,
            "deletion_requests": list(message.deletion_requests),
            "plan": PLAN.dump_python(message.plan, mode="json"),
            "review_date": message.review_date and message.review_date.isoformat(),
            "asks_to_remember": message.asks_to_remember,
        }


def _to_message(row: MessageRow) -> StoredMessage:
    return StoredMessage(
        role=row.role,
        text=row.content,
        created_at=row.created_at,
        input_tokens=row.input_tokens,
        output_tokens=row.output_tokens,
        deletion_requests=tuple(str(task_id) for task_id in row.deletion_requests),
        plan=row.plan,
        review_date=row.review_date,
        asks_to_remember=row.asks_to_remember,
    )
