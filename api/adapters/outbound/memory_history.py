"""Outbound adapter: conversation kept in memory, for tests and evals."""

import datetime as dt

from application.history import StoredMessage


class MemoryHistory:
    """Implement the MessageHistory port with a list."""

    def __init__(self) -> None:
        self._messages: list[StoredMessage] = []

    def recent(self, limit: int) -> list[StoredMessage]:
        """Return the last messages, from oldest to newest."""
        return self._messages[-limit:]

    def add(self, question: StoredMessage, reply: StoredMessage) -> None:
        """Store a question and its reply."""
        self._messages += [question, reply]

    def add_review(self, message: StoredMessage) -> None:
        """Store the message of a review, unless its day already has one."""
        if message.review_date and not self.has_review(message.review_date):
            self._messages.append(message)

    def has_review(self, day: dt.date) -> bool:
        """Tell whether the message of the review of a day is stored."""
        return any(message.review_date == day for message in self._messages)
