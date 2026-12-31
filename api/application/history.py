"""Port that stores the conversation with the user."""

import datetime as dt
from dataclasses import dataclass
from typing import Literal, Protocol

from domain.day_plan import DayPlan


@dataclass(frozen=True)
class StoredMessage:
    """A message of the user or a reply, with the instant at which it was saved.

    `deletion_requests` has the tasks that a reply asked to delete, which wait for the
    confirmation of the user, and `plan` the one that a reply proposed.
    """

    role: Literal["user", "assistant"]
    text: str
    created_at: dt.datetime
    input_tokens: int | None = None
    output_tokens: int | None = None
    deletion_requests: tuple[str, ...] = ()
    plan: DayPlan | None = None


class MessageHistory(Protocol):
    """Port: any place that can store the conversation."""

    def recent(self, limit: int) -> list[StoredMessage]:
        """Return the last messages, from oldest to newest."""
        ...

    def add(self, question: StoredMessage, reply: StoredMessage) -> None:
        """Store a question and its reply: both or neither."""
        ...
