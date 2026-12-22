"""Test that the entry point connects the configuration and the application."""

import datetime as dt
import runpy
from collections.abc import Sequence
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from application.model import (
    ConversationItem,
    ModelReply,
    ToolCall,
    ToolDefinition,
    ToolResults,
    UserMessage,
)
from config import Settings

MAIN = Path(__file__).resolve().parent.parent / "main.py"


@pytest.fixture(autouse=True)
def configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ignore the real api/.env and define valid values, with a fake key."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("CHAT_MODEL", "test-model")
    monkeypatch.setenv("TIME_ZONE", "Europe/Madrid")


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

        def generate(
            self,
            instructions: str,
            tools: Sequence[ToolDefinition],
            conversation: Sequence[ConversationItem],
        ) -> ModelReply:
            return ModelReply(self._text, "finished", 1, 1)

    monkeypatch.setattr("adapters.outbound.anthropic_model.AnthropicModel", FakeModel)

    client = TestClient(runpy.run_path(str(MAIN))["app"])

    response = client.post("/chat", json={"message": "Hola"})
    assert response.json() == {"reply": "test-key test-model"}


def test_a_task_created_in_a_message_appears_in_the_next_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tomorrow = dt.datetime.now(ZoneInfo("Europe/Madrid")).date() + dt.timedelta(days=1)
    day = tomorrow.isoformat()
    calls = {
        "create": ToolCall(
            "call_1",
            "create_task",
            {"title": "Dentista", "date": day, "time": "10:00"}
            | {"duration_minutes": None, "whole_week": False},
        ),
        "view": ToolCall("call_1", "view_agenda", {"start": day, "end": day}),
    }

    class FakeModel:
        def __init__(self, api_key: str, model: str) -> None:
            pass

        def generate(
            self,
            instructions: str,
            tools: Sequence[ToolDefinition],
            conversation: Sequence[ConversationItem],
        ) -> ModelReply:
            last = conversation[-1]
            if isinstance(last, UserMessage):
                return ModelReply("", "tools", 1, 1, (calls[last.text],))
            assert isinstance(last, ToolResults)
            return ModelReply(last.results[0].content, "finished", 1, 1)

    monkeypatch.setattr("adapters.outbound.anthropic_model.AnthropicModel", FakeModel)
    client = TestClient(runpy.run_path(str(MAIN))["app"])

    client.post("/chat", json={"message": "create"})
    response = client.post("/chat", json={"message": "view"})

    assert "Dentista" in response.json()["reply"]


@pytest.mark.parametrize(
    "variable", ["APP_ENV", "ANTHROPIC_API_KEY", "CHAT_MODEL", "TIME_ZONE"]
)
def test_does_not_start_without_configuration(
    variable: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(variable)

    with pytest.raises(ValidationError, match=variable.lower()):
        runpy.run_path(str(MAIN))
