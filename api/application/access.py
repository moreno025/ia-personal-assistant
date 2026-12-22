"""Who can use the assistant, and the port that identifies the owner of a session."""

from typing import Protocol
from uuid import UUID


class InvalidSessionError(Exception):
    """The token is not authentic, has expired or belongs to another project."""


class ForbiddenUserError(Exception):
    """The session is valid, but its user is not the authorized one."""


class SessionsUnavailableError(Exception):
    """The session could not be checked, so it must not be accepted."""


class Sessions(Protocol):
    """Port: any service that can tell whose session a token is."""

    def user_of(self, token: str) -> UUID:
        """Return the user, or raise one of the session errors."""
        ...


class Access:
    """Allow only the authorized user."""

    def __init__(self, sessions: Sessions, authorized_user: UUID) -> None:
        self._sessions = sessions
        self._authorized_user = authorized_user

    def check(self, token: str) -> None:
        """Return without a value if the user can enter, or raise an error."""
        if self._sessions.user_of(token) != self._authorized_user:
            raise ForbiddenUserError
