"""Port that stores the conversation with the user."""

import datetime as dt
from dataclasses import dataclass
from typing import Literal, Protocol

from domain.day_plan import DayPlan


@dataclass(frozen=True)
class StoredMessage:
    """A message of the user or a reply, with the instant at which it was saved.

    `deletion_requests` has the tasks and memories that a reply asked to delete, which
    wait for the confirmation of the user, and `plan` the one that a reply proposed.
    `review_date` is the day that the message of a review talks about: it has no
    question.
    `asks_to_remember` tells that a reply asked for permission to remember something
    delicate, which only the next message can give.
    """

    role: Literal["user", "assistant"]
    text: str
    created_at: dt.datetime
    input_tokens: int | None = None
    output_tokens: int | None = None
    deletion_requests: tuple[str, ...] = ()
    plan: DayPlan | None = None
    review_date: dt.date | None = None
    asks_to_remember: bool = False


class MessageHistory(Protocol):
    """Port: any place that can store the conversation."""

    def recent(self, limit: int) -> list[StoredMessage]:
        """Return the last messages, from oldest to newest."""
        ...

    def add(self, question: StoredMessage, reply: StoredMessage) -> None:
        """Store a question and its reply: both or neither."""
        ...

    def add_review(self, message: StoredMessage) -> None:
        """Store the message of a review, unless its day already has one."""
        ...

    def has_review(self, day: dt.date) -> bool:
        """Tell whether the message of the review of a day is stored."""
        ...
