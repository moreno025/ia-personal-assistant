"""Test the HTTP endpoints without starting a server."""

import datetime as dt
from collections.abc import Sequence

import pytest
from fastapi.testclient import TestClient

from adapters.inbound.http import CHANGES_SAVED, create_app
from adapters.outbound.memory_history import MemoryHistory
from adapters.outbound.memory_tasks import MemoryTasks
from application.chat import Chat
from application.history import StoredMessage
from application.model import (
    ConversationItem,
    Instructions,
    ModelReply,
    ModelUnavailableError,
    ToolCall,
    ToolDefinition,
    UserMessage,
)
from application.storage import StorageUnavailableError
from application.task_tools import TaskTools
from application.tasks import Tasks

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
    ) -> None:
        self.messages: list[str] = []
        self._complete = complete
        self._available = available
        self._call = call

    def generate(
        self,
        instructions: Instructions,
        tools: Sequence[ToolDefinition],
        conversation: Sequence[ConversationItem],
    ) -> ModelReply:
        self.messages += [i.text for i in conversation if isinstance(i, UserMessage)]
        if self._call and len(conversation) == 1:
            return ModelReply("", "tools", 50, 20, (self._call,))
        if not self._available:
            raise ModelUnavailableError("private cause")
        if not self._complete:
            return ModelReply("Hola", "incomplete", 50, 20)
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


def create_client(
    model: FakeModel | None = None,
    docs_enabled: bool = False,
    history: MemoryHistory | None = None,
) -> TestClient:
    tools = TaskTools(Tasks(MemoryTasks(), lambda: NOW))
    chat = Chat(model or FakeModel(), tools, history or MemoryHistory(), lambda: NOW)
    return TestClient(create_app(docs_enabled=docs_enabled, chat=chat))


def test_health_returns_only_the_status() -> None:
    response = create_client().get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
@pytest.mark.parametrize(("docs_enabled", "status"), [(True, 200), (False, 404)])
def test_documentation_can_be_disabled(
    path: str, docs_enabled: bool, status: int
) -> None:
    client = create_client(docs_enabled=docs_enabled)

    assert client.get(path).status_code == status


def test_chat_returns_only_the_reply() -> None:
    response = create_client().post("/chat", json={"message": "Hola"})

    assert response.status_code == 200
    assert response.json() == {"reply": "Hola, ¿qué tal?"}


@pytest.mark.parametrize(
    ("model", "status", "detail"),
    [
        (FakeModel(available=False), 503, "The assistant is not available"),
        (FakeModel(complete=False), 502, "The assistant could not finish"),
    ],
)
def test_chat_errors_do_not_reveal_the_cause(
    model: FakeModel, status: int, detail: str
) -> None:
    response = create_client(model).post("/chat", json={"message": "Hola"})

    assert response.status_code == status
    assert response.json() == {"detail": detail}


@pytest.mark.parametrize(
    ("model", "status", "detail"),
    [
        (FakeModel(available=False, call=CREATE), 503, "after saving changes"),
        (FakeModel(complete=False, call=CREATE), 502, "after saving changes"),
        (FakeModel(available=False, call=VIEW), 503, "is not available"),
    ],
)
def test_chat_errors_tell_if_changes_were_saved(
    model: FakeModel, status: int, detail: str
) -> None:
    response = create_client(model).post("/chat", json={"message": "Hola"})

    assert response.status_code == status
    assert detail in response.json()["detail"]


@pytest.mark.parametrize(
    ("fails_reading", "call", "detail"),
    [
        (True, CREATE, "The assistant is not available"),
        (False, None, "The assistant is not available"),
        (False, CREATE, CHANGES_SAVED),
    ],
)
def test_unavailable_data_is_a_503_without_the_cause(
    fails_reading: bool, call: ToolCall | None, detail: str
) -> None:
    client = create_client(FakeModel(call=call), history=BrokenHistory(fails_reading))

    response = client.post("/chat", json={"message": "Hola"})

    assert response.status_code == 503
    assert response.json() == {"detail": detail}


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
