"""Connection with the data API of Supabase, shared by its adapters."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager

import httpx
from postgrest import APIError, SyncPostgrestClient

from application.storage import StorageUnavailableError

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10.0


def create_supabase_client(
    url: str, secret_key: str, transport: httpx.BaseTransport | None = None
) -> SyncPostgrestClient:
    """Create a client that never repeats a request on its own."""
    base_url = f"{url.rstrip('/')}/rest/v1"
    return SyncPostgrestClient(
        base_url,
        headers={"apikey": secret_key},
        http_client=httpx.Client(
            base_url=base_url, timeout=TIMEOUT_SECONDS, transport=transport
        ),
        retry_enabled=False,
    )


@contextmanager
def storage_errors() -> Iterator[None]:
    """Turn any failure of a request into a StorageUnavailableError."""
    try:
        yield
    except APIError as error:
        # Only the code: the message can repeat the content of the row.
        logger.error("Storage request rejected: code=%s", error.code)
        raise StorageUnavailableError from None
    except httpx.HTTPError as error:
        logger.error("Storage request failed: %s", type(error).__name__)
        raise StorageUnavailableError from None
