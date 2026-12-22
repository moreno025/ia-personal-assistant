"""Outbound adapter: conversation kept in memory, for tests and evals."""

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
