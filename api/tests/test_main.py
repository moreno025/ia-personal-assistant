"""Test that the entry point connects the configuration and the application."""

import runpy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from config import Settings

MAIN = Path(__file__).resolve().parent.parent / "main.py"


@pytest.fixture(autouse=True)
def without_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ignore the real api/.env and the real variable."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.delenv("APP_ENV", raising=False)


@pytest.mark.parametrize(
    ("app_env", "docs_status"), [("development", 200), ("production", 404)]
)
def test_documentation_depends_on_the_environment(
    app_env: str, docs_status: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", app_env)

    # Runs main.py from scratch, as Uvicorn does when it starts.
    client = TestClient(runpy.run_path(str(MAIN))["app"])

    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == docs_status


def test_does_not_start_without_configuration() -> None:
    with pytest.raises(ValidationError, match="app_env"):
        runpy.run_path(str(MAIN))
