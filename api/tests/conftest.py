"""Users of the local database for the tests marked with `database`."""

import os
from collections.abc import Callable, Iterator
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import httpx
import pytest
from postgrest import SyncPostgrestClient

from adapters.outbound.supabase_client import create_supabase_client


def _local_database() -> tuple[str, str]:
    """Return its address and key, given by scripts/check.py --database."""
    url = os.environ["TEST_SUPABASE_URL"]
    assert urlsplit(url).hostname == "127.0.0.1", "Only the local database is allowed"
    return url, os.environ["TEST_SUPABASE_SECRET_KEY"]


@pytest.fixture
def supabase() -> SyncPostgrestClient:
    return create_supabase_client(*_local_database())


@pytest.fixture
def new_user() -> Iterator[Callable[[], UUID]]:
    """Create invented users, and delete them with all their rows at the end."""
    url, key = _local_database()
    created: list[UUID] = []
    with httpx.Client(
        base_url=f"{url}/auth/v1/admin", headers={"apikey": key}
    ) as admin:

        def create() -> UUID:
            response = admin.post("/users", json={"email": f"{uuid4()}@example.com"})
            response.raise_for_status()
            created.append(UUID(response.json()["id"]))
            return created[-1]

        yield create
        for user_id in created:
            admin.delete(f"/users/{user_id}").raise_for_status()


@pytest.fixture
def new_session(new_user: Callable[[], UUID]) -> Callable[[], tuple[UUID, str]]:
    """Sign in with an invented user, and return its identifier and its token."""
    url, key = _local_database()

    def create() -> tuple[UUID, str]:
        user = new_user()
        credentials = {"email": f"{user}@example.com", "password": str(uuid4())}
        with httpx.Client(base_url=f"{url}/auth/v1", headers={"apikey": key}) as client:
            client.put(
                f"/admin/users/{user}", json=credentials | {"email_confirm": True}
            ).raise_for_status()
            response = client.post(
                "/token", params={"grant_type": "password"}, json=credentials
            )
            response.raise_for_status()
        return user, response.json()["access_token"]

    return create
