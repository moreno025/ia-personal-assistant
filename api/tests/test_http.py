"""Test the HTTP endpoints without starting a server."""

import asyncio
import datetime as dt
import json
import threading
from collections.abc import Callable, Sequence
from typing import Any
from uuid import UUID

import httpx2
import pytest
from fastapi import APIRouter, FastAPI
from fastapi.routing import iter_route_contexts
from fastapi.testclient import TestClient
from starlette.requests import ClientDisconnect
from starlette.types import ASGIApp, Message

from adapters.inbound.http import create_app
from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_memories import MemoryMemories
from adapters.outbound.memory_phrases import MemoryPhrases
from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.memory_subscriptions import MemorySubscriptions
from adapters.outbound.memory_tasks import MemoryTasks
from application.access import (
    Access,
    InvalidSessionError,
    SessionsUnavailableError,
)
from application.chat import Chat
from application.history import StoredMessage
from application.memories import Memories
from application.model import (
    ConversationItem,
    Instructions,
    ModelReply,
    ModelUnavailableError,
    ToolCall,
    ToolDefinition,
    UserMessage,
)
from application.notifications import Delivery, Notification, Notifications
from application.phrases import Phrases
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.storage import StorageUnavailableError
from application.tasks import Tasks
from application.tools import AssistantTools
from domain.device import Device
from domain.task import Task

AUTHORIZED = UUID("00000000-0000-4000-8000-00000000000a")
OTHER = UUID("00000000-0000-4000-8000-00000000000b")
NOW = dt.datetime(2030, 1, 15, 18, 0, tzinfo=dt.UTC)
CREATE = ToolCall(
    "call_1",
    "create_task",
    {
        "title": "Dentista",
        "date": "2030-01-16",
        "time": None,
        "duration_minutes": None,
        "whole_week": False,
    },
)
VIEW = ToolCall("call_1", "view_agenda", {"start": "2030-01-15", "end": "2030-01-16"})


class FakeModel:
    """Ask for a tool if there is one, then reply or fail."""

    def __init__(
        self,
        complete: bool = True,
        available: bool = True,
        call: ToolCall | None = None,
        text_before_call: str = "",
        error: Exception | None = None,
    ) -> None:
        self.messages: list[str] = []
        self._complete = complete
        self._available = available
        self._call = call
        self._text_before_call = text_before_call
        self._error = error

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        self.messages += [i.text for i in conversation if isinstance(i, UserMessage)]
        if self._call and len(conversation) == 1:
            if self._text_before_call:
                on_text(self._text_before_call)
            return ModelReply(self._text_before_call, "tools", 50, 20, (self._call,))
        if self._error:
            raise self._error
        if not self._available:
            raise ModelUnavailableError("private cause")
        on_text("Hola")
        if not self._complete:
            return ModelReply("Hola", "incomplete", 50, 20)
        on_text(", ¿qué tal?")
        return ModelReply("Hola, ¿qué tal?", "finished", 50, 20)


class BrokenHistory(MemoryHistory):
    """Fail when reading or when saving."""

    def __init__(self, fails_reading: bool) -> None:
        super().__init__()
        self._fails_reading = fails_reading

    def recent(self, limit: int) -> list[StoredMessage]:
        if self._fails_reading:
            raise StorageUnavailableError("private cause")
        return super().recent(limit)

    def add(self, question: StoredMessage, reply: StoredMessage) -> None:
        raise StorageUnavailableError("private cause")


class FakeSessions:
    """Know two tokens, `mine` and `other`, or be unavailable."""

    def user_of(self, token: str) -> UUID:
        if token == "unavailable":
            raise SessionsUnavailableError("private cause")
        if token not in ("mine", "other"):
            raise InvalidSessionError("private cause")
        return AUTHORIZED if token == "mine" else OTHER


class UnusedNotifier:
    def send(self, device: Device, notification: Notification) -> Delivery:
        raise AssertionError("No notification is expected")


def create_client(
    model: FakeModel | None = None,
    docs_enabled: bool = False,
    history: MemoryHistory | None = None,
    authorization: str | None = "Bearer mine",
    repository: MemoryTasks | None = None,
) -> TestClient:
    tasks = Tasks(repository or MemoryTasks(), lambda: NOW)
    preferences = Preferences(MemorySettings())
    memories = Memories(MemoryMemories(), lambda: NOW)
    chat = Chat(
        model or FakeModel(),
        AssistantTools(
            tasks,
            preferences,
            ReviewReasons(MemoryReviews(), lambda: NOW),
            memories,
        ),
        preferences,
        history or MemoryHistory(),
        lambda: NOW,
    )
    access = Access(FakeSessions(), AUTHORIZED)
    return TestClient(
        create_app(
            docs_enabled=docs_enabled,
            chat=chat,
            access=access,
            tasks=tasks,
            preferences=preferences,
            memories=memories,
            phrases=Phrases(MemoryPhrases(), lambda: NOW),
            notifications=Notifications(
                MemorySubscriptions(), UnusedNotifier(), MemoryHistory(), lambda: NOW
            ),
            push_public_key="public-key",
        ),
        headers={"Authorization": authorization} if authorization else None,
    )


def open_endpoints(app: FastAPI) -> set[str]:
    """Return the endpoints that do not answer 401 without a session."""
    client = TestClient(app)
    endpoints = {
        (method, str(route.path))
        for route in iter_route_contexts(app.routes)
        for method in route.methods or {"GET"}
    }
    assert {
        ("POST", "/chat"),
        ("GET", "/messages"),
        ("GET", "/agenda"),
        ("POST", "/tasks"),
        ("PATCH", "/tasks/{task_id}"),
        ("GET", "/memories"),
        ("PATCH", "/memories/{memory_id}"),
        ("DELETE", "/memories/{memory_id}"),
        ("GET", "/phrases"),
        ("POST", "/phrases"),
        ("PATCH", "/phrases/{phrase_id}"),
        ("DELETE", "/phrases/{phrase_id}"),
        ("GET", "/phrases/today"),
        ("DELETE", "/tasks/{task_id}"),
        ("GET", "/settings"),
        ("PATCH", "/settings"),
        ("GET", "/push/key"),
        ("POST", "/push/subscribe"),
        ("POST", "/push/unsubscribe"),
        ("POST", "/push/test"),
    } <= endpoints
    return {
        f"{method} {path}"
        for method, path in endpoints
        if client.request(method, path).status_code != 401
    }


def test_only_health_is_open() -> None:
    app = create_client().app
    assert isinstance(app, FastAPI)

    assert open_endpoints(app) == {"GET /health"}


def test_endpoint_without_protection_is_detected() -> None:
    app = create_client().app
    assert isinstance(app, FastAPI)
    router = APIRouter(prefix="/goals")
    router.add_api_route("/{goal_id}", lambda: None, methods=["DELETE"])
    app.include_router(router)

    assert open_endpoints(app) == {"GET /health", "DELETE /goals/{goal_id}"}


@pytest.mark.parametrize(
    ("authorization", "status", "detail", "log"),
    [
        (None, 401, "Not authenticated", "Access rejected: no token"),
        ("Basic mine", 401, "Not authenticated", "Access rejected: no token"),
        ("Bearer ", 401, "Not authenticated", "Access rejected: no token"),
        ("Bearer expired", 401, "Not authenticated", None),
        ("Bearer forged", 401, "Not authenticated", None),
        ("Bearer other", 403, "Not allowed", "Access rejected: another user"),
        ("Bearer unavailable", 503, "The session cannot be checked", None),
    ],
)
def test_rejected_request_does_nothing_and_reveals_nothing(
    authorization: str | None,
    status: int,
    detail: str,
    log: str | None,
    caplog: pytest.LogCaptureFixture,
) -> None:
    model, history = FakeModel(), MemoryHistory()
    client = create_client(model, history=history, authorization=authorization)

    response = client.post("/chat?access_token=mine", json={"message": "Hola"})

    assert response.status_code == status
    assert response.json() == {"detail": detail}
    assert response.headers.get("WWW-Authenticate") == (
        "Bearer" if status == 401 else None
    )
    assert model.messages == []
    assert history.recent(20) == []
    warnings = [r.message for r in caplog.records if r.name == "adapters.inbound.http"]
    assert warnings == ([log] if log else [])


def test_documentation_asks_for_the_token() -> None:
    schema = create_client(docs_enabled=True).get("/openapi.json").json()

    assert schema["paths"]["/chat"]["post"]["security"] == [{"HTTPBearer": []}]
    assert "security" not in schema["paths"]["/health"]["get"]


def test_health_returns_only_the_status() -> None:
    response = create_client(authorization=None).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
@pytest.mark.parametrize(("docs_enabled", "status"), [(True, 200), (False, 404)])
def test_documentation_can_be_disabled(
    path: str, docs_enabled: bool, status: int
) -> None:
    client = create_client(docs_enabled=docs_enabled)

    assert client.get(path).status_code == status


def events_of(response: httpx2.Response) -> list[dict[str, Any]]:
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/x-ndjson"
    assert response.text.endswith("\n")
    return [json.loads(line) for line in response.text.splitlines()]


def failed(code: str, changes_saved: bool = False) -> dict[str, Any]:
    return {"type": "error", "code": code, "changes_saved": changes_saved}


def test_chat_sends_the_text_and_then_the_finished_reply() -> None:
    response = create_client().post("/chat", json={"message": "Hola"})

    assert events_of(response) == [
        {"type": "text", "text": "Hola"},
        {"type": "text", "text": ", ¿qué tal?"},
        {
            "type": "done",
            "reply": "Hola, ¿qué tal?",
            "created_at": "2030-01-15T18:00:00Z",
            "awaits_deletion": False,
            "plan": None,
        },
    ]


def test_chat_discards_the_text_written_before_a_tool() -> None:
    model = FakeModel(call=CREATE, text_before_call="Voy a\nguardarlo")

    events = events_of(create_client(model).post("/chat", json={"message": "Hola"}))

    assert events[:2] == [
        {"type": "text", "text": "Voy a\nguardarlo"},
        {"type": "discard"},
    ]
    assert events[-1]["reply"] == "Hola, ¿qué tal?"


@pytest.mark.parametrize(
    ("model", "last"),
    [
        (FakeModel(available=False), failed("unavailable")),
        (FakeModel(complete=False), failed("incomplete")),
        (FakeModel(available=False, call=CREATE), failed("unavailable", True)),
        (FakeModel(complete=False, call=CREATE), failed("incomplete", True)),
        (FakeModel(available=False, call=VIEW), failed("unavailable")),
        (FakeModel(error=RuntimeError("private cause")), failed("unavailable")),
        (
            FakeModel(error=RuntimeError("private cause"), call=CREATE),
            failed("unavailable", True),
        ),
    ],
)
def test_failures_are_the_last_event_and_do_not_reveal_the_cause(
    model: FakeModel, last: dict[str, Any]
) -> None:
    events = events_of(create_client(model).post("/chat", json={"message": "Hola"}))

    assert events[-1] == last
    assert {event["type"] for event in events[:-1]} <= {"text"}


@pytest.mark.parametrize(
    ("fails_reading", "call", "changes_saved"),
    [(True, CREATE, False), (False, None, False), (False, CREATE, True)],
)
def test_unavailable_data_ends_the_stream(
    fails_reading: bool, call: ToolCall | None, changes_saved: bool
) -> None:
    model = FakeModel(call=call)
    client = create_client(model, history=BrokenHistory(fails_reading))

    events = events_of(client.post("/chat", json={"message": "Hola"}))

    assert events[-1] == failed("unavailable", changes_saved)
    assert (model.messages == []) is fails_reading


class SlowModel(FakeModel):
    """Write the beginning of a reply and wait before finishing it."""

    def __init__(self) -> None:
        super().__init__()
        self.may_finish = threading.Event()

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
        on_text: Callable[[str], None],
    ) -> ModelReply:
        on_text("Hola")
        if not self.may_finish.wait(timeout=5):
            raise ModelUnavailableError
        return ModelReply("Hola, ¿qué tal?", "finished", 50, 20)


def send_to(app: ASGIApp, on_chunk: Callable[[bytes], None]) -> None:
    """Send a message as a server would: the test client waits until the end."""
    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.4"},
        "method": "POST",
        "path": "/chat",
        "raw_path": b"/chat",
        "query_string": b"",
        "headers": [
            (b"authorization", b"Bearer mine"),
            (b"content-type", b"application/json"),
        ],
    }

    async def receive() -> Message:
        return {"type": "http.request", "body": b'{"message": "Hola"}'}

    async def send(message: Message) -> None:
        if message.get("body"):
            on_chunk(message["body"])

    async def run() -> None:
        await app(scope, receive, send)

    asyncio.run(run())


def test_text_arrives_before_the_model_finishes() -> None:
    model = SlowModel()
    chunks: list[bytes] = []

    def on_chunk(chunk: bytes) -> None:
        chunks.append(chunk)
        model.may_finish.set()

    send_to(create_client(model).app, on_chunk)

    assert [json.loads(chunk)["type"] for chunk in chunks] == ["text", "done"]


def test_reply_is_stored_even_if_the_client_disconnects() -> None:
    stored = threading.Event()

    class WatchedHistory(MemoryHistory):
        def add(self, question: StoredMessage, reply: StoredMessage) -> None:
            super().add(question, reply)
            stored.set()

    model, history = SlowModel(), WatchedHistory()

    def disconnect(chunk: bytes) -> None:
        raise OSError

    with pytest.raises(ClientDisconnect):
        send_to(create_client(model, history=history).app, disconnect)
    assert history.recent(20) == []
    model.may_finish.set()

    assert stored.wait(timeout=5)
    assert [m.text for m in history.recent(20)] == ["Hola", "Hola, ¿qué tal?"]


@pytest.mark.parametrize(
    "body", [{}, {"message": ""}, {"message": " \n "}, {"message": "a" * 4001}]
)
def test_chat_rejects_invalid_messages_without_calling_the_model(
    body: dict[str, str],
) -> None:
    model = FakeModel()

    response = create_client(model).post("/chat", json=body)

    assert response.status_code == 422
    assert model.messages == []


def test_chat_accepts_the_longest_message_without_the_spaces_around_it() -> None:
    model = FakeModel()

    response = create_client(model).post("/chat", json={"message": f" {'a' * 4000}\n"})

    assert response.status_code == 200
    assert model.messages == ["a" * 4000]


def test_messages_are_the_last_50_from_oldest_to_newest() -> None:
    history = MemoryHistory()
    for number in range(30):
        history.add(
            StoredMessage("user", f"P{number}", NOW),
            StoredMessage("assistant", f"R{number}", NOW),
        )

    response = create_client(history=history).get("/messages")

    assert response.status_code == 200
    texts = [message["text"] for message in response.json()]
    assert len(texts) == 50
    assert (texts[0], texts[-1]) == ("P5", "R29")


def test_messages_have_only_what_the_user_sees() -> None:
    history = MemoryHistory()
    madrid = dt.timezone(dt.timedelta(hours=1))
    history.add(
        StoredMessage("user", "Borra el dentista", NOW.astimezone(madrid)),
        StoredMessage("assistant", "¿Lo borro?", NOW, 2500, 40, ("private-id",)),
    )

    response = create_client(history=history).get("/messages")

    assert response.json() == [
        {
            "role": "user",
            "text": "Borra el dentista",
            "created_at": "2030-01-15T18:00:00Z",
            "awaits_deletion": False,
            "plan": None,
            "review": False,
        },
        {
            "role": "assistant",
            "text": "¿Lo borro?",
            "created_at": "2030-01-15T18:00:00Z",
            "awaits_deletion": True,
            "plan": None,
            "review": False,
        },
    ]


def test_plan_is_in_the_reply_and_in_its_message_without_identifiers() -> None:
    tomorrow = dt.date(2030, 1, 16)
    repository = MemoryTasks()
    repository.save(Task("id-1", "Dentista", tomorrow, dt.time(10)))
    repository.save(Task("id-2", "Gimnasio", tomorrow))
    placed = [{"task_id": "id-2", "time": "18:00", "duration_minutes": 60}]
    arguments = {"date": "2030-01-16", "start": None, "end": None, "tasks": placed}
    model = FakeModel(call=ToolCall("call_1", "plan_day", arguments))
    client = create_client(model, repository=repository)

    response = client.post("/chat", json={"message": "Organízame mañana"})
    repository.delete("id-2", dt.datetime.now(dt.UTC))
    messages = client.get("/messages")

    plan = {
        "date": "2030-01-16",
        "start": "09:00",
        "end": "21:00",
        "entries": [
            {
                "title": "Dentista",
                "time": "10:00",
                "duration_minutes": None,
                "fixed": True,
                "duration_proposed": False,
            },
            {
                "title": "Gimnasio",
                "time": "18:00",
                "duration_minutes": 60,
                "fixed": False,
                "duration_proposed": True,
            },
        ],
    }
    assert events_of(response)[-1]["plan"] == plan
    assert [message["plan"] for message in messages.json()] == [None, plan]
    assert "id-" not in response.text + messages.text


def test_only_the_message_of_a_review_is_marked() -> None:
    history = MemoryHistory()
    history.add(
        StoredMessage("user", "Hola", NOW), StoredMessage("assistant", "Hola", NOW)
    )
    history.add_review(
        StoredMessage("assistant", "¿Y el banco?", NOW, review_date=NOW.date())
    )

    messages = create_client(history=history).get("/messages").json()

    assert [message["review"] for message in messages] == [False, False, True]


def test_there_can_be_no_messages_yet() -> None:
    response = create_client().get("/messages")

    assert (response.status_code, response.json()) == (200, [])


def test_reply_and_stored_message_have_the_same_instant() -> None:
    client = create_client()

    done = events_of(client.post("/chat", json={"message": "Hola"}))[-1]

    assert client.get("/messages").json()[-1]["created_at"] == done["created_at"]


def test_messages_are_unavailable_without_the_database() -> None:
    client = create_client(history=BrokenHistory(fails_reading=True))

    response = client.get("/messages")

    assert response.status_code == 503
    assert response.json() == {"detail": "The messages are not available"}
