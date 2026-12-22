"""Test the Anthropic adapter with a simulated connection: no network, no cost."""

import json
import logging
from collections.abc import Callable

import httpx2
import pytest
from anthropic import DefaultHttpxClient

from adapters.outbound.anthropic_model import AnthropicModel
from application.chat import ModelReply, ModelUnavailableError

KEY = "test-key-that-must-stay-private"

Handler = Callable[[httpx2.Request], httpx2.Response]


def create_model(handler: Handler) -> AnthropicModel:
    client = DefaultHttpxClient(transport=httpx2.MockTransport(handler))
    return AnthropicModel(api_key=KEY, model="test-model", http_client=client)


def success(stop_reason: str = "end_turn") -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "test-model",
            "content": [
                {"type": "thinking", "thinking": "Razonando", "signature": "x"},
                {"type": "text", "text": "Hola, "},
                {"type": "text", "text": "¿qué tal?"},
            ],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 50, "output_tokens": 20},
        },
    )


def failure(status: int, kind: str, message: str) -> httpx2.Response:
    return httpx2.Response(
        status,
        json={"type": "error", "error": {"type": kind, "message": message}},
        headers={"request-id": "req_1", "retry-after-ms": "1"},
    )


def test_sends_the_request_with_its_limits_to_the_official_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://other.example")
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return success()

    create_model(handler).generate("Sé breve", "Hola")

    [request] = requests
    assert request.url == "https://api.anthropic.com/v1/messages"
    assert json.loads(request.content) == {
        "model": "test-model",
        "max_tokens": 4096,
        "output_config": {"effort": "low"},
        "system": "Sé breve",
        "messages": [{"role": "user", "content": "Hola"}],
    }


def test_returns_only_the_text_and_the_tokens() -> None:
    reply = create_model(lambda _: success()).generate("Sé breve", "Hola")

    assert reply == ModelReply(
        "Hola, ¿qué tal?", complete=True, input_tokens=50, output_tokens=20
    )


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens", "future_reason"])
def test_only_an_ended_turn_is_complete(stop_reason: str) -> None:
    reply = create_model(lambda _: success(stop_reason)).generate("Sé breve", "Hola")

    assert not reply.complete


@pytest.mark.parametrize(
    ("status", "kind", "message"),
    [
        (401, "authentication_error", "invalid key"),
        (400, "invalid_request_error", "You have reached your usage limits"),
    ],
)
def test_rejected_request_is_logged_without_the_key(
    status: int, kind: str, message: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    model = create_model(lambda _: failure(status, kind, message))

    with pytest.raises(ModelUnavailableError):
        model.generate("Sé breve", "mensaje privado")

    assert f"status={status} type={kind} request_id=req_1" in caplog.text
    assert message in caplog.text
    assert KEY not in caplog.text
    assert "mensaje privado" not in caplog.text


@pytest.mark.parametrize("error", [httpx2.ConnectError, httpx2.ReadTimeout])
def test_connection_problems_make_the_model_unavailable(
    error: type[httpx2.TransportError],
) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise error("failed", request=request)

    with pytest.raises(ModelUnavailableError):
        create_model(handler).generate("Sé breve", "Hola")


def test_temporary_failure_is_retried_only_once() -> None:
    attempts: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts.append(request)
        return failure(500, "api_error", "try later")

    with pytest.raises(ModelUnavailableError):
        create_model(handler).generate("Sé breve", "Hola")

    assert len(attempts) == 2
