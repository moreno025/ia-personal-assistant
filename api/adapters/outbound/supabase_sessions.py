"""Checks the access tokens of Supabase Auth with its public keys."""

import logging
from uuid import UUID

import jwt

from application.access import InvalidSessionError, SessionsUnavailableError

logger = logging.getLogger(__name__)

ALGORITHM = "ES256"
AUDIENCE = "authenticated"
CLOCK_MARGIN_SECONDS = 10
KEYS_LIFETIME_SECONDS = 300
TIMEOUT_SECONDS = 5


class SupabaseSessions:
    """Implements Sessions without a request to Supabase for each token."""

    def __init__(self, url: str) -> None:
        self._issuer = f"{url.rstrip('/')}/auth/v1"
        self._keys = jwt.PyJWKClient(
            f"{self._issuer}/.well-known/jwks.json",
            lifespan=KEYS_LIFETIME_SECONDS,
            timeout=TIMEOUT_SECONDS,
        )

    def user_of(self, token: str) -> UUID:
        """Return the user of an authentic and current token."""
        try:
            key_id = jwt.get_unverified_header(token).get("kid")
            if key_id is None:
                raise jwt.InvalidTokenError
            claims = jwt.decode(
                token,
                self._signing_key(key_id),
                algorithms=[ALGORITHM],
                audience=AUDIENCE,
                issuer=self._issuer,
                leeway=CLOCK_MARGIN_SECONDS,
                options={"require": ["exp", "sub"]},
            )
            return UUID(claims["sub"])
        except (jwt.PyJWTError, ValueError) as error:
            # Only the type: the message can repeat the address or the key identifier.
            logger.warning("Session rejected: %s", type(error).__name__)
            raise InvalidSessionError from None

    def _signing_key(self, key_id: str) -> jwt.PyJWK:
        try:
            self._keys.get_signing_keys()
        except (jwt.PyJWTError, ValueError, OSError) as error:
            raise _unavailable(error) from None
        try:
            return self._keys.get_signing_key(key_id)
        except (
            jwt.PyJWKClientConnectionError,
            jwt.PyJWKSetError,
            ValueError,
            OSError,
        ) as error:
            raise _unavailable(error) from None


def _unavailable(error: Exception) -> SessionsUnavailableError:
    logger.error("Public keys not available: %s", type(error).__name__)
    return SessionsUnavailableError()
