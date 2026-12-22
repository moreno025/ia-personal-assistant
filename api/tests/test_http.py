"""Test the HTTP endpoints without starting a server."""

import pytest
from fastapi.testclient import TestClient

from adapters.inbound.http import create_app


def test_health_returns_only_the_status() -> None:
    client = TestClient(create_app(docs_enabled=False))

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
@pytest.mark.parametrize(("docs_enabled", "status"), [(True, 200), (False, 404)])
def test_documentation_can_be_disabled(
    path: str, docs_enabled: bool, status: int
) -> None:
    client = TestClient(create_app(docs_enabled=docs_enabled))

    assert client.get(path).status_code == status
