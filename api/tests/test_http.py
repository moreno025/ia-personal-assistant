"""Test the HTTP endpoints without starting a server."""

import pytest
from fastapi.testclient import TestClient

from adapters.inbound.http import create_app
from application.chat import Chat, ModelReply, ModelUnavailableError


class FakeModel:
    """Return a fixed reply, or fail, and remember the messages it received."""

    def __init__(self, complete: bool = True, available: bool = True) -> None:
        self.messages: list[str] = []
        self._complete = complete
        self._available = available

    def generate(self, instructions: str, message: str) -> ModelReply:
        self.messages.append(message)
        if not self._available:
            raise ModelUnavailableError("private cause")
        return ModelReply("Hola, ¿qué tal?", self._complete, 50, 20)


def create_client(
    model: FakeModel | None = None, docs_enabled: bool = False
) -> TestClient:
    chat = Chat(model or FakeModel())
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
