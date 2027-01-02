"""Test that the entry point connects the configuration and the application."""

import datetime as dt
import json
import logging
import runpy
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

import httpx
import httpx2
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from adapters.outbound import supabase_client
from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_tasks import MemoryTasks
from adapters.outbound.web_push import WebPush
from application.model import (
    ConversationItem,
    Instructions,
    ModelReply,
    ToolCall,
    ToolDefinition,
    ToolResults,
    UserMessage,
)
from config import Settings

USER_ID = "00000000-0000-4000-8000-00000000000a"
SESSION = {"Authorization": "Bearer test-token"}
MAIN = Path(__file__).resolve().parent.parent / "main.py"


def last_event(response: httpx2.Response) -> dict[str, Any]:
    """Return the event that ends the stream."""
    event: dict[str, Any] = json.loads(response.text.splitlines()[-1])
    return event


@pytest.fixture(autouse=True)
def configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ignore the real api/.env and define valid values, with a fake key."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("CHAT_MODEL", "test-model")
    monkeypatch.setenv("TIME_ZONE", "Europe/Madrid")
    monkeypatch.setenv("SUPABASE_URL", "https://project.example")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "test-secret")
    monkeypatch.setenv("USER_ID", USER_ID)
    monkeypatch.setenv("VAPID_PRIVATE_KEY", "AQEB" * 10 + "AQE")
    monkeypatch.setenv("VAPID_CONTACT", "https://app.example")


@pytest.fixture
def memory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace Supabase, which is not available in these tests."""
    tasks, history = MemoryTasks(), MemoryHistory()
    package = "adapters.outbound"
    settings, memories = MemorySettings(), MemoryMemories()
    monkeypatch.setattr(
        f"{package}.supabase_memories.SupabaseMemories", lambda *_: memories
    )
    monkeypatch.setattr(f"{package}.supabase_tasks.SupabaseTasks", lambda *_: tasks)
    monkeypatch.setattr(
        f"{package}.supabase_settings.SupabaseSettings", lambda *_: settings
    )
    monkeypatch.setattr(
        f"{package}.supabase_history.SupabaseHistory", lambda *_: history
    )


@pytest.fixture
def session(monkeypatch: pytest.MonkeyPatch) -> None:
    """Accept only `test-token`, issued by the configured project."""

    class FakeSessions:
        def __init__(self, url: str) -> None:
            assert url == "https://project.example"

        def user_of(self, token: str) -> UUID:
            assert token == "test-token"
            return UUID(USER_ID)

    monkeypatch.setattr(
        "adapters.outbound.supabase_sessions.SupabaseSessions", FakeSessions
    )


@pytest.fixture
def log_levels() -> Iterator[None]:
    """Restore the level that main.py changes."""
    level = logging.getLogger("httpx").level
    logging.getLogger("httpx").setLevel(logging.NOTSET)
    yield
    logging.getLogger("httpx").setLevel(level)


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
    memory: None,
    session: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeModel:
        def __init__(self, api_key: str, model: str) -> None:
            self._text = f"{api_key} {model}"

        def generate(
            self,
            instructions: Instructions,
            tools: Sequence[ToolDefinition],
            conversation: Sequence[ConversationItem],
            on_text: Callable[[str], None],
        ) -> ModelReply:
            return ModelReply(self._text, "finished", 1, 1)

    monkeypatch.setattr("adapters.outbound.anthropic_model.AnthropicModel", FakeModel)

    client = TestClient(runpy.run_path(str(MAIN))["app"], headers=SESSION)

    response = client.post("/chat", json={"message": "Hola"})
    assert last_event(response)["reply"] == "test-key test-model"


def test_a_task_created_in_a_message_appears_in_the_next_one(
    memory: None,
    session: None,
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
            instructions: Instructions,
            tools: Sequence[ToolDefinition],
            conversation: Sequence[ConversationItem],
            on_text: Callable[[str], None],
        ) -> ModelReply:
            last = conversation[-1]
            if isinstance(last, UserMessage):
                return ModelReply("", "tools", 1, 1, (calls[last.text],))
            assert isinstance(last, ToolResults)
            return ModelReply(last.results[0].content, "finished", 1, 1)

    monkeypatch.setattr("adapters.outbound.anthropic_model.AnthropicModel", FakeModel)
    client = TestClient(runpy.run_path(str(MAIN))["app"], headers=SESSION)

    client.post("/chat", json={"message": "create"})
    response = client.post("/chat", json={"message": "view"})

    assert "Dentista" in last_event(response)["reply"]


@pytest.mark.parametrize("status", [201, 400])
def test_log_has_nothing_private_when_using_supabase(
    status: int,
    log_levels: None,
    session: None,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "GET":
            return httpx.Response(200, json=[], request=request)
        body = {"code": "23514", "message": request.content.decode()}
        return httpx.Response(status, json=body, request=request)

    class FakeModel:
        def __init__(self, api_key: str, model: str) -> None:
            pass

        def generate(
            self,
            instructions: Instructions,
            tools: Sequence[ToolDefinition],
            conversation: Sequence[ConversationItem],
            on_text: Callable[[str], None],
        ) -> ModelReply:
            on_text("respuesta privada")
            return ModelReply("respuesta privada", "finished", 1, 1)

    create = supabase_client.create_supabase_client
    monkeypatch.setattr(
        supabase_client,
        "create_supabase_client",
        lambda url, secret_key: create(url, secret_key, httpx.MockTransport(handler)),
    )
    monkeypatch.setattr("adapters.outbound.anthropic_model.AnthropicModel", FakeModel)
    caplog.set_level(logging.INFO)
    client = TestClient(runpy.run_path(str(MAIN))["app"], headers=SESSION)

    response = client.post("/chat", json={"message": "mensaje privado"})

    assert last_event(response)["type"] == ("done" if status == 201 else "error")
    assert [request.method for request in requests] == ["GET", "GET", "GET", "POST"]
    assert "Model reply" in caplog.text
    for private in (
        "privad",
        USER_ID,
        "project.example",
        "test-secret",
        "test-token",
    ):
        assert private not in caplog.text


@pytest.mark.parametrize("works", [True, False])
def test_log_has_nothing_private_when_changing_tasks(
    works: bool,
    log_levels: None,
    session: None,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    task_id = "10000000-0000-4000-8000-000000000001"
    row = {
        "id": task_id,
        "title": "tarea privada",
        "date": "2030-01-15",
        "time": None,
        "duration_minutes": None,
        "whole_week": False,
        "status": "pending",
        "times_postponed": 0,
        "closed_at": None,
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json=[row], request=request)
        if works:
            return httpx.Response(200, json=[], request=request)
        body = {"code": "23514", "message": f"tarea privada {task_id}"}
        return httpx.Response(400, json=body, request=request)

    create = supabase_client.create_supabase_client
    monkeypatch.setattr(
        supabase_client,
        "create_supabase_client",
        lambda url, secret_key: create(url, secret_key, httpx.MockTransport(handler)),
    )
    # The test client also logs the addresses that it requests.
    caplog.set_level(logging.WARNING, "httpx2")
    caplog.set_level(logging.INFO)
    client = TestClient(runpy.run_path(str(MAIN))["app"], headers=SESSION)
    path = f"/tasks/{task_id}"
    new = {"title": "otra privada", "date": "2099-01-15"}

    statuses = [
        client.get("/agenda").status_code,
        client.post("/tasks", json=new).status_code,
        client.patch(path, json={"title": "otra privada"}).status_code,
        client.patch(path, json={"status": "done"}).status_code,
        client.patch(path, json={"title": " "}).status_code,
        client.delete(path).status_code,
    ]
    logging.getLogger("uvicorn.access").info(
        '%s - "%s %s HTTP/%s" %d', "127.0.0.1:1", "DELETE", path, "1.1", 204
    )

    assert statuses == (
        [200, 201, 200, 200, 422, 204] if works else [200, 503, 503, 503, 422, 503]
    )
    assert "DELETE /tasks/{id} HTTP/1.1" in caplog.text
    for private in ("privada", task_id, USER_ID):
        assert private not in caplog.text


@pytest.mark.parametrize("works", [True, False])
def test_log_has_nothing_private_when_changing_memories(
    works: bool,
    log_levels: None,
    session: None,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    memory_id = "10000000-0000-4000-8000-000000000001"
    row = {"id": memory_id, "kind": "taste", "content": "gusto privado", "reason": None}

    def handler(request: httpx.Request) -> httpx.Response:
        if works or request.method == "GET":
            return httpx.Response(200, json=[row], request=request)
        body = {"code": "23514", "message": f"gusto privado {memory_id}"}
        return httpx.Response(400, json=body, request=request)

    create = supabase_client.create_supabase_client
    monkeypatch.setattr(
        supabase_client,
        "create_supabase_client",
        lambda url, secret_key: create(url, secret_key, httpx.MockTransport(handler)),
    )
    # The test client also logs the addresses that it requests.
    caplog.set_level(logging.WARNING, "httpx2")
    caplog.set_level(logging.INFO)
    client = TestClient(runpy.run_path(str(MAIN))["app"], headers=SESSION)
    path = f"/memories/{memory_id}"

    statuses = [
        client.get("/memories").status_code,
        client.patch(path, json={"content": "otro privado"}).status_code,
        client.patch(path, json={"content": " "}).status_code,
        client.delete(path).status_code,
    ]
    logging.getLogger("uvicorn.access").info(
        '%s - "%s %s HTTP/%s" %d', "127.0.0.1:1", "PATCH", path, "1.1", 200
    )

    assert statuses == ([200, 200, 422, 204] if works else [200, 503, 422, 503])
    assert "PATCH /memories/{id} HTTP/1.1" in caplog.text
    for private in ("privado", memory_id, USER_ID):
        assert private not in caplog.text


@pytest.mark.parametrize("works", [True, False])
def test_log_has_nothing_private_when_using_phrases(
    works: bool,
    log_levels: None,
    session: None,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    phrase_id = "10000000-0000-4000-8000-000000000001"
    row = {
        "id": phrase_id,
        "text": "frase privada",
        "author": "persona privada",
        "work": None,
        "text_en": None,
        "author_en": None,
        "work_en": None,
        "shown_on": None,
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if works or request.method == "GET":
            return httpx.Response(200, json=[row], request=request)
        body = {"code": "23514", "message": f"frase privada {phrase_id}"}
        return httpx.Response(400, json=body, request=request)

    create = supabase_client.create_supabase_client
    monkeypatch.setattr(
        supabase_client,
        "create_supabase_client",
        lambda url, secret_key: create(url, secret_key, httpx.MockTransport(handler)),
    )
    # The test client also logs the addresses that it requests.
    caplog.set_level(logging.WARNING, "httpx2")
    caplog.set_level(logging.INFO)
    client = TestClient(runpy.run_path(str(MAIN))["app"], headers=SESSION)
    path = f"/phrases/{phrase_id}"

    statuses = [
        client.get("/phrases").status_code,
        client.get("/phrases/today").status_code,
        client.post("/phrases", json={"text": "otra privada"}).status_code,
        client.patch(path, json={"text": "otra privada"}).status_code,
        client.patch(path, json={"text": " "}).status_code,
        client.delete(path).status_code,
    ]
    for method, address in (("PATCH", path), ("GET", "/phrases/today")):
        logging.getLogger("uvicorn.access").info(
            '%s - "%s %s HTTP/%s" %d', "127.0.0.1:1", method, address, "1.1", 200
        )

    assert statuses == (
        [200, 200, 201, 200, 422, 204] if works else [200, 503, 503, 503, 422, 503]
    )
    assert "PATCH /phrases/{id} HTTP/1.1" in caplog.text
    assert "GET /phrases/today HTTP/1.1" in caplog.text
    for private in ("privada", phrase_id, USER_ID):
        assert private not in caplog.text


def test_public_key_belongs_to_the_configured_private_one(session: None) -> None:
    client = TestClient(runpy.run_path(str(MAIN))["app"], headers=SESSION)

    key = client.get("/push/key").json()["public_key"]

    assert key == WebPush("AQEB" * 10 + "AQE", "https://app.example").public_key
    assert len(key) == 87


def test_rejected_token_does_not_reach_the_log(
    log_levels: None, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    client = TestClient(runpy.run_path(str(MAIN))["app"], headers=SESSION)

    response = client.post("/chat", json={"message": "mensaje privado"})

    assert response.status_code == 401
    assert "Session rejected: DecodeError" in caplog.text
    assert "test-token" not in caplog.text
    assert "privado" not in caplog.text


@pytest.mark.parametrize(
    "variable",
    [
        "APP_ENV",
        "ANTHROPIC_API_KEY",
        "CHAT_MODEL",
        "TIME_ZONE",
        "SUPABASE_URL",
        "SUPABASE_SECRET_KEY",
        "USER_ID",
        "VAPID_PRIVATE_KEY",
        "VAPID_CONTACT",
    ],
)
def test_does_not_start_without_configuration(
    variable: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(variable)

    with pytest.raises(ValidationError, match=variable.lower()):
        runpy.run_path(str(MAIN))
