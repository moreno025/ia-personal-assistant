"""How the stored conversation is written for the model."""

import datetime as dt
from collections.abc import Sequence

from application.history import StoredMessage
from application.model import AssistantMessage, ConversationItem, UserMessage
from application.tool_base import WEEKDAYS

NIGHTLY_REVIEW = "(Nightly review. The user has not written anything.)"


def remember(
    messages: Sequence[StoredMessage], zone: dt.tzinfo | None
) -> list[ConversationItem]:
    """Write the messages with the date of the user, from oldest to newest.

    A review has no question, so it goes after a note that says so. A reply whose
    question is not among the messages is left out.
    """
    if messages and messages[0].role == "assistant" and not messages[0].review_date:
        messages = messages[1:]
    conversation: list[ConversationItem] = []
    for message in messages:
        if message.role == "user":
            conversation.append(write_dated(message.text, message.created_at, zone))
            continue
        if message.review_date:
            conversation.append(write_dated(NIGHTLY_REVIEW, message.created_at, zone))
        conversation.append(AssistantMessage(message.text))
    return conversation


def write_dated(text: str, instant: dt.datetime, zone: dt.tzinfo | None) -> UserMessage:
    """Write what the model receives as the user, with its day and time."""
    sent = instant.astimezone(zone)
    return UserMessage(f"[{describe_day(sent.date())} {sent:%H:%M}] {text}")


def describe_day(day: dt.date) -> str:
    """Write a day with its name, which the model could get wrong."""
    return f"{WEEKDAYS[day.weekday()]} {day.isoformat()}"
