"""Test the Anthropic adapter with a simulated connection: no network, no cost."""

import json
import logging
from collections.abc import Callable, Iterator
from typing import Any

import httpx2
import pytest
from anthropic import DefaultHttpxClient

from adapters.outbound.anthropic_model import AnthropicModel
from application.model import (
    AssistantMessage,
    Instructions,
    ModelUnavailableError,
    ToolCall,
    ToolDefinition,
    ToolResult,
    ToolResults,
    UserMessage,
)

KEY = "test-key-that-must-stay-private"
BRIEF = Instructions("Sé breve", "Hoy es martes")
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


def ignore(text: str) -> None:
    """Receive the text of the tests that do not look at it."""


def written(
    content: list[dict[str, Any]], stop_reason: str = "end_turn", **cache: int
) -> list[bytes]:
    """Return the events with which the provider writes that content."""
    message: dict[str, Any] = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "test-model",
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": {"input_tokens": 50, "output_tokens": 1} | cache,
    }
    events: list[dict[str, Any]] = [{"type": "message_start", "message": message}]
    for index, block in enumerate(content):
        empty, deltas = pieces(block)
        position = {"index": index}
        events.append(
            {"type": "content_block_start", "content_block": empty} | position
        )
        events += [
            {"type": "content_block_delta", "delta": delta} | position
            for delta in deltas
        ]
        events.append({"type": "content_block_stop"} | position)
    events += [
        {
            "type": "message_delta",
            "delta": {"stop_reason": stop_reason, "stop_sequence": None},
            "usage": {"output_tokens": 20},
        },
        {"type": "message_stop"},
    ]
    return [encode(event) for event in events]


def encode(event: dict[str, Any]) -> bytes:
    return f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode()


def pieces(block: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Return a block as it starts and what completes it, in two pieces of text."""
    match block["type"]:
        case "text":
            half = len(block["text"]) // 2
            halves = (block["text"][:half], block["text"][half:])
            return block | {"text": ""}, [
                {"type": "text_delta", "text": text} for text in halves
            ]
        case "thinking":
            return block | {"thinking": "", "signature": ""}, [
                {"type": "thinking_delta", "thinking": block["thinking"]},
                {"type": "signature_delta", "signature": block["signature"]},
            ]
        case _:
            arguments = json.dumps(block["input"])
            return block | {"input": {}}, [
                {"type": "input_json_delta", "partial_json": arguments[:5]},
                {"type": "input_json_delta", "partial_json": arguments[5:]},
            ]


class Connection(httpx2.SyncByteStream):
    """Send some events and then finish, or fail with an error."""

    def __init__(
        self, events: list[bytes], error: httpx2.TransportError | None = None
    ) -> None:
        self._events = events
        self._error = error

    def __iter__(self) -> Iterator[bytes]:
        yield from self._events
        if self._error:
            raise self._error


def stream(
    events: list[bytes], error: httpx2.TransportError | None = None
) -> httpx2.Response:
    return httpx2.Response(
        200,
        headers={"content-type": "text/event-stream", "request-id": "req_1"},
        stream=Connection(events, error),
    )


def success(
    stop_reason: str = "end_turn",
    content: list[dict[str, Any]] | None = None,
    **cache: int,
) -> httpx2.Response:
    default = [
        {"type": "thinking", "thinking": "Razonando", "signature": "x"},
        {"type": "text", "text": "Hola, "},
        {"type": "text", "text": "¿qué tal?"},
    ]
    return stream(written(content or default, stop_reason, **cache))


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

    create_model(handler).generate(BRIEF, [], HELLO, ignore)

    [request] = requests
    assert request.url == "https://api.anthropic.com/v1/messages"
    assert json.loads(request.content) == {
        "model": "test-model",
        "max_tokens": 4096,
        "output_config": {"effort": "low"},
        "system": [
            {
                "type": "text",
                "text": "Sé breve",
                "cache_control": {"type": "ephemeral"},
            },
            {"type": "text", "text": "Hoy es martes"},
        ],
        "cache_control": {"type": "ephemeral"},
        "messages": [{"role": "user", "content": "Hola"}],
        "stream": True,
    }


def test_returns_only_the_text_and_the_tokens() -> None:
    reply = create_model(lambda _: success()).generate(BRIEF, [], HELLO, ignore)

    assert (reply.text, reply.outcome) == ("Hola, ¿qué tal?", "finished")
    assert (reply.input_tokens, reply.output_tokens) == (50, 20)
    assert reply.tool_calls == ()


def test_input_tokens_include_those_of_the_cache() -> None:
    model = create_model(
        lambda _: success(cache_read_input_tokens=2000, cache_creation_input_tokens=300)
    )

    reply = model.generate(BRIEF, [], HELLO, ignore)

    assert reply.input_tokens == 2350
    assert (reply.cache_read_tokens, reply.cache_write_tokens) == (2000, 300)


def test_tools_and_fixed_text_are_the_same_at_another_time() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return success()

    model = create_model(handler)
    for now in ("Son las 10:00", "Son las 10:01"):
        model.generate(Instructions("Sé breve", now), [TOOL], HELLO, ignore)

    first, second = bodies
    assert first["tools"] == second["tools"]
    assert first["system"][0] == second["system"][0]
    assert first["system"][1] != second["system"][1]


def test_lasting_part_goes_between_the_others_with_its_own_mark() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return success()

    instructions = Instructions("Sé breve", "Hoy es martes", lasting="Le gusta el té")
    create_model(handler).generate(instructions, [TOOL], HELLO, ignore)

    mark = {"cache_control": {"type": "ephemeral"}}
    assert bodies[0]["system"] == [
        {"type": "text", "text": "Sé breve"} | mark,
        {"type": "text", "text": "Le gusta el té"} | mark,
        {"type": "text", "text": "Hoy es martes"},
    ]


def test_previous_messages_are_sent_as_text_before_the_new_one() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return success()

    create_model(handler).generate(
        BRIEF,
        [TOOL],
        [UserMessage("Mañana dentista"), AssistantMessage("¿A qué hora?"), *HELLO],
        ignore,
    )

    assert bodies[0]["messages"] == [
        {"role": "user", "content": "Mañana dentista"},
        {"role": "assistant", "content": "¿A qué hora?"},
        {"role": "user", "content": "Hola"},
    ]


def test_asks_for_tools_only_when_the_stop_reason_says_so() -> None:
    model = create_model(lambda _: success("tool_use", CALLS))

    reply = model.generate(BRIEF, [TOOL], HELLO, ignore)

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

    reply = model.generate(BRIEF, [TOOL], HELLO, ignore)

    assert reply.outcome == "incomplete"
    assert reply.tool_calls == ()


def test_second_request_returns_the_response_unchanged_with_all_the_results() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return success("tool_use", CALLS) if len(requests) == 1 else success()

    model = create_model(handler)
    reply = model.generate(BRIEF, [TOOL], HELLO, ignore)
    results = ToolResults(
        (
            ToolResult("call_1", "saved", data_changed=True),
            ToolResult("call_2", "failed", is_error=True),
        )
    )
    model.generate(BRIEF, [TOOL], [*HELLO, reply, results], ignore)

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
        model.generate(BRIEF, [], [UserMessage("mensaje privado")], ignore)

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
        create_model(handler).generate(BRIEF, [], HELLO, ignore)


def test_temporary_failure_is_retried_only_once() -> None:
    attempts: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts.append(request)
        return failure(500, "api_error", "try later")

    with pytest.raises(ModelUnavailableError):
        create_model(handler).generate(BRIEF, [], HELLO, ignore)

    assert len(attempts) == 2


def test_sends_each_piece_of_the_text_and_nothing_else() -> None:
    received: list[str] = []
    model = create_model(lambda _: success("tool_use", CALLS))

    reply = model.generate(BRIEF, [TOOL], HELLO, received.append)

    assert received == ["V", "oy"]
    assert reply.text == "Voy"


def test_text_is_sent_before_the_model_finishes() -> None:
    received: list[str] = []
    events = written([{"type": "text", "text": "Hola"}])

    class Watched(Connection):
        def __iter__(self) -> Iterator[bytes]:
            yield from events[:3]
            assert received == ["Ho"]
            yield from events[3:]

    response = httpx2.Response(200, stream=Watched([]))
    create_model(lambda _: response).generate(BRIEF, [], HELLO, received.append)

    assert received == ["Ho", "la"]


OVERLOADED = encode(
    {"type": "error", "error": {"type": "overloaded_error", "message": "busy"}}
)
UNREADABLE = b"event: content_block_delta\ndata: {private\n\n"


@pytest.mark.parametrize(
    ("last", "error", "log"),
    [
        ([], httpx2.ReadError("lost"), "Model request failed: APIConnectionError"),
        ([], httpx2.RemoteProtocolError("cut"), "Model request failed"),
        ([], httpx2.ReadTimeout("slow"), "Model request failed: APITimeoutError"),
        ([], None, "Model response ended before it was finished"),
        ([OVERLOADED], None, "type=overloaded_error"),
        ([UNREADABLE], None, "Model response not valid: JSONDecodeError"),
    ],
)
def test_failure_in_the_middle_of_the_text_is_not_retried(
    last: list[bytes],
    error: httpx2.TransportError | None,
    log: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    attempts: list[httpx2.Request] = []
    received: list[str] = []
    beginning = written(
        [{"type": "text", "text": "texto privado"}], cache_read_input_tokens=2000
    )[:3]

    def handler(request: httpx2.Request) -> httpx2.Response:
        attempts.append(request)
        return stream(beginning + last, error)

    with pytest.raises(ModelUnavailableError):
        create_model(handler).generate(BRIEF, [], HELLO, received.append)

    assert received == ["texto "]
    assert len(attempts) == 1
    assert log in caplog.text
    assert "input_tokens=2050 output_tokens=1 cache_read_tokens=2000" in caplog.text
    assert "privat" not in caplog.text
    assert "privado" not in caplog.text


def test_empty_response_makes_the_model_unavailable() -> None:
    with pytest.raises(ModelUnavailableError):
        create_model(lambda _: stream([])).generate(BRIEF, [], HELLO, ignore)


def test_call_cut_off_by_the_length_limit_is_incomplete() -> None:
    events = written([FIRST_CALL], "max_tokens")
    del events[3]

    reply = create_model(lambda _: stream(events)).generate(
        BRIEF, [TOOL], HELLO, ignore
    )

    assert (reply.outcome, reply.tool_calls) == ("incomplete", ())


def test_arguments_that_cannot_be_read_do_not_reach_the_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    events = written([FIRST_CALL], "tool_use")
    events[2] = (
        events[2]
        .replace(b"partial_json", b"ignored")
        .replace(b'"ignored": "{\\"tit"', b'"partial_json": "}privado"')
    )
    assert b"}privado" in events[2]

    with pytest.raises(ModelUnavailableError):
        create_model(lambda _: stream(events)).generate(BRIEF, [TOOL], HELLO, ignore)

    assert "Model response not valid: ValueError" in caplog.text
    assert "privado" not in caplog.text
