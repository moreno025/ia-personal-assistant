"""Test tokens issued by the local Supabase, instead of simulated ones."""

import os
from collections.abc import Callable
from uuid import UUID, uuid4

import httpx
import jwt
import pytest

from adapters.outbound.supabase_sessions import SupabaseSessions
from application.access import Access, ForbiddenUserError

pytestmark = pytest.mark.database

NewSession = Callable[[], tuple[UUID, str]]


def test_real_token_has_the_expected_format_and_is_accepted(
    new_session: NewSession,
) -> None:
    url = os.environ["TEST_SUPABASE_URL"]
    user, token = new_session()

    claims = jwt.decode(token, options={"verify_signature": False})
    assert jwt.get_unverified_header(token)["alg"] == "ES256"
    assert claims["iss"] == f"{url}/auth/v1"
    assert claims["aud"] == "authenticated"
    assert SupabaseSessions(url).user_of(token) == user


def test_only_the_authorized_user_can_enter(new_session: NewSession) -> None:
    user, token = new_session()
    _, other_token = new_session()
    access = Access(SupabaseSessions(os.environ["TEST_SUPABASE_URL"]), user)

    access.check(token)
    with pytest.raises(ForbiddenUserError):
        access.check(other_token)


@pytest.mark.parametrize("table", ["tasks", "messages"])
@pytest.mark.parametrize("method", ["GET", "POST", "PATCH", "DELETE"])
def test_real_token_does_not_open_the_tables(
    method: str, table: str, new_session: NewSession
) -> None:
    user, token = new_session()

    response = httpx.request(
        method,
        f"{os.environ['TEST_SUPABASE_URL']}/rest/v1/{table}",
        params=None if method == "POST" else {"user_id": f"eq.{user}"},
        headers={
            "apikey": os.environ["TEST_SUPABASE_PUBLISHABLE_KEY"],
            "Authorization": f"Bearer {token}",
        },
        json={"user_id": str(user)} if method in ("POST", "PATCH") else None,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "42501"


def test_nobody_can_sign_up() -> None:
    response = httpx.post(
        f"{os.environ['TEST_SUPABASE_URL']}/auth/v1/signup",
        headers={"apikey": os.environ["TEST_SUPABASE_PUBLISHABLE_KEY"]},
        json={"email": f"{uuid4()}@example.com", "password": str(uuid4())},
    )

    assert response.status_code == 422
    assert response.json()["error_code"] == "signup_disabled"
