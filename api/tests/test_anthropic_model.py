"""Test the Anthropic adapter with a simulated connection: no network, no cost."""

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx2
import pytest
from anthropic import DefaultHttpxClient

from adapters.outbound.anthropic_model import AnthropicModel
from application.model import (
    ModelUnavailableError,
    ToolCall,
    ToolDefinition,
    ToolResult,
    ToolResults,
    UserMessage,
)

KEY = "test-key-that-must-stay-private"
HELLO = [UserMessage("Hola")]
TOOL = ToolDefinition("create_task", "Save a task", {"type": "object"})
THINKING = {"type": "thinking", "thinking": "", "signature": "signed-by-provider"}
FIRST_CALL = {
    "type": "tool_use",
    "id": "call_1",
    "name": "create_task",
    "input": {"title": "Dentista"},
}
SECOND_CALL = FIRST_CALL | {"id": "call_2", "input": {"title": "Compra"}}
CALLS: list[dict[str, Any]] = [
    THINKING,
    {"type": "text", "text": "Voy"},
    FIRST_CALL,
    SECOND_CALL,
]

Handler = Callable[[httpx2.Request], httpx2.Response]


def create_model(handler: Handler) -> AnthropicModel:
    client = DefaultHttpxClient(transport=httpx2.MockTransport(handler))
    return AnthropicModel(api_key=KEY, model="test-model", http_client=client)


def success(
    stop_reason: str = "end_turn", content: list[dict[str, Any]] | None = None
) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "test-model",
            "content": content
            or [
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

    create_model(handler).generate("Sé breve", [], HELLO)

    [request] = requests
    assert request.url == "https://api.anthropic.com/v1/messages"
    assert json.loads(request.content) == {
        "model": "test-model",
        "max_tokens": 4096,
        "output_config": {"effort": "low"},
        "system": "Sé breve",
        "tools": [],
        "messages": [{"role": "user", "content": "Hola"}],
    }


def test_returns_only_the_text_and_the_tokens() -> None:
    reply = create_model(lambda _: success()).generate("Sé breve", [], HELLO)

    assert (reply.text, reply.outcome) == ("Hola, ¿qué tal?", "finished")
    assert (reply.input_tokens, reply.output_tokens) == (50, 20)
    assert reply.tool_calls == ()


def test_asks_for_tools_only_when_the_stop_reason_says_so() -> None:
    model = create_model(lambda _: success("tool_use", CALLS))

    reply = model.generate("Sé breve", [TOOL], HELLO)

    assert reply.outcome == "tools"
    assert reply.tool_calls == (
        ToolCall("call_1", "create_task", {"title": "Dentista"}),
        ToolCall("call_2", "create_task", {"title": "Compra"}),
    )


@pytest.mark.parametrize(
    "stop_reason",
    ["refusal", "max_tokens", "schema_enforcement_failed", "future_reason"],
)
def test_any_other_stop_is_incomplete_and_its_calls_are_ignored(
    stop_reason: str,
) -> None:
    model = create_model(lambda _: success(stop_reason, CALLS))

    reply = model.generate("Sé breve", [TOOL], HELLO)

    assert reply.outcome == "incomplete"
    assert reply.tool_calls == ()


def test_second_request_returns_the_response_unchanged_with_all_the_results() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return success("tool_use", CALLS) if len(requests) == 1 else success()

    model = create_model(handler)
    reply = model.generate("Sé breve", [TOOL], HELLO)
    results = ToolResults(
        (
            ToolResult("call_1", "saved", data_changed=True),
            ToolResult("call_2", "failed", is_error=True),
        )
    )
    model.generate("Sé breve", [TOOL], [*HELLO, reply, results])

    body = json.loads(requests[1].content)
    assert body["tools"] == [
        {
            "name": "create_task",
            "description": "Save a task",
            "input_schema": {"type": "object"},
            "strict": True,
        }
    ]
    assert body["messages"] == [
        {"role": "user", "content": "Hola"},
        {"role": "assistant", "content": CALLS},
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "call_1",
                    "content": "saved",
                    "is_error": False,
                },
                {
                    "type": "tool_result",
                    "tool_use_id": "call_2",
                    "content": "failed",
                    "is_error": True,
                },
            ],
        },
    ]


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
        model.generate("Sé breve", [], [UserMessage("mensaje privado")])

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
        create_model(handler).generate("Sé breve", [], HELLO)


def test_temporary_failure_is_retried_only_once() -> None:
    attempts: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts.append(request)
        return failure(500, "api_error", "try later")

    with pytest.raises(ModelUnavailableError):
        create_model(handler).generate("Sé breve", [], HELLO)

    assert len(attempts) == 2
