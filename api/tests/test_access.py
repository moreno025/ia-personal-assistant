"""Test who is allowed to use the assistant."""

from uuid import UUID

import pytest

from application.access import (
    Access,
    ForbiddenUserError,
    InvalidSessionError,
    SessionsUnavailableError,
)

AUTHORIZED = UUID("00000000-0000-4000-8000-00000000000a")
OTHER = UUID("00000000-0000-4000-8000-00000000000b")


class FakeSessions:
    """Know the owner of each token, or always fail."""

    def __init__(self, error: Exception | None = None) -> None:
        self._error = error

    def user_of(self, token: str) -> UUID:
        if self._error:
            raise self._error
        return {"mine": AUTHORIZED, "other": OTHER}[token]


def test_authorized_user_can_enter() -> None:
    Access(FakeSessions(), AUTHORIZED).check("mine")


def test_another_user_is_forbidden() -> None:
    with pytest.raises(ForbiddenUserError):
        Access(FakeSessions(), AUTHORIZED).check("other")


@pytest.mark.parametrize("error", [InvalidSessionError(), SessionsUnavailableError()])
def test_session_that_cannot_be_trusted_never_enters(error: Exception) -> None:
    with pytest.raises(type(error)):
        Access(FakeSessions(error), AUTHORIZED).check("mine")
