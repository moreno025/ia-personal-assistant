"""Test that the entry point connects the configuration and the application."""

import runpy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from application.chat import ModelReply
from config import Settings

MAIN = Path(__file__).resolve().parent.parent / "main.py"


@pytest.fixture(autouse=True)
def configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ignore the real api/.env and define valid values, with a fake key."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("CHAT_MODEL", "test-model")


@pytest.mark.parametrize(
    ("app_env", "docs_status"), [("development", 200), ("production", 404)]
)
def test_documentation_depends_on_the_environment(
    app_env: str, docs_status: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", app_env)

    client = TestClient(runpy.run_path(str(MAIN))["app"])

    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == docs_status


def test_chat_uses_the_configured_key_and_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeModel:
        def __init__(self, api_key: str, model: str) -> None:
            self._text = f"{api_key} {model}"

        def generate(self, instructions: str, message: str) -> ModelReply:
            return ModelReply(self._text, True, 1, 1)

    monkeypatch.setattr("adapters.outbound.anthropic_model.AnthropicModel", FakeModel)

    client = TestClient(runpy.run_path(str(MAIN))["app"])

    response = client.post("/chat", json={"message": "Hola"})
    assert response.json() == {"reply": "test-key test-model"}


@pytest.mark.parametrize("variable", ["APP_ENV", "ANTHROPIC_API_KEY", "CHAT_MODEL"])
def test_does_not_start_without_configuration(
    variable: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(variable)

    with pytest.raises(ValidationError, match=variable.lower()):
        runpy.run_path(str(MAIN))
