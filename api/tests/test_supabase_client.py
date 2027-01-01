"""Test the Supabase adapters with a simulated connection: no Docker, no network."""

import datetime as dt
import logging
from collections.abc import Callable
from uuid import UUID

import httpx
import pytest

from adapters.outbound.supabase_client import create_supabase_client
from adapters.outbound.supabase_history import SupabaseHistory
from adapters.outbound.supabase_reviews import SupabaseReviews
from adapters.outbound.supabase_tasks import SupabaseTasks
from application.history import StoredMessage
from application.storage import StorageUnavailableError
from domain.task import Task

KEY = "sb_secret_that-must-stay-private"
USER = UUID("00000000-0000-4000-8000-00000000000a")
TASK = Task(
    "10000000-0000-4000-8000-000000000001", "título privado", dt.date(2030, 1, 14)
)
NOW = dt.datetime.now(dt.UTC)
MESSAGE = StoredMessage("user", "mensaje privado", NOW)

Handler = Callable[[httpx.Request], httpx.Response]
Action = Callable[[Handler], object]


def tasks(handler: Handler) -> SupabaseTasks:
    client = create_supabase_client(
        "https://project.example/", KEY, httpx.MockTransport(handler)
    )
    return SupabaseTasks(client, USER)


def history(handler: Handler) -> SupabaseHistory:
    client = create_supabase_client(
        "https://project.example", KEY, httpx.MockTransport(handler)
    )
    return SupabaseHistory(client, USER)


def reviews(handler: Handler) -> SupabaseReviews:
    client = create_supabase_client(
        "https://project.example", KEY, httpx.MockTransport(handler)
    )
    return SupabaseReviews(client, USER)


ACTIONS: list[Action] = [
    lambda handler: tasks(handler).get(TASK.id),
    lambda handler: tasks(handler).between(TASK.date, TASK.date),
    lambda handler: tasks(handler).save(TASK),
    lambda handler: tasks(handler).delete(TASK.id, NOW),
    lambda handler: tasks(handler).completed_between(NOW, NOW),
    lambda handler: history(handler).recent(20),
    lambda handler: history(handler).add(MESSAGE, MESSAGE),
    lambda handler: history(handler).add_review(MESSAGE),
    lambda handler: history(handler).has_review(TASK.date),
    lambda handler: reviews(handler).get(TASK.date),
    lambda handler: reviews(handler).last(),
    lambda handler: reviews(handler).set_reasons(TASK.date, "motivo privado"),
]


@pytest.mark.parametrize("action", ACTIONS)
def test_every_request_has_the_key_only_in_its_header_and_the_user(
    action: Action,
) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=[], request=request)

    action(handler)

    [request] = requests
    assert str(request.url).startswith("https://project.example/rest/v1/")
    assert request.headers["apikey"] == KEY
    assert "authorization" not in request.headers
    assert KEY not in str(request.url)
    if request.method == "POST":
        assert str(USER) in request.content.decode()
    else:
        assert request.url.params["user_id"] == f"eq.{USER}"


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("error", [httpx.ConnectError, httpx.ReadTimeout])
def test_connection_problems_are_not_retried(
    action: Action, error: type[httpx.TransportError], caplog: pytest.LogCaptureFixture
) -> None:
    attempts: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(request)
        raise error("private cause", request=request)

    with pytest.raises(StorageUnavailableError):
        action(handler)

    assert len(attempts) == 1
    assert error.__name__ in caplog.text
    assert "private cause" not in caplog.text


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("status", [400, 401, 503])
def test_rejection_is_logged_only_with_its_code(
    action: Action, status: int, caplog: pytest.LogCaptureFixture
) -> None:
    body = {
        "code": "23514",
        "message": "violates check of título privado",
        "details": f"Failing row contains ({USER}, mensaje privado).",
        "hint": None,
    }

    with pytest.raises(StorageUnavailableError):
        action(lambda request: httpx.Response(status, json=body, request=request))

    assert "code=23514" in caplog.text
    assert "privado" not in caplog.text
    assert str(USER) not in caplog.text


def test_page_of_a_proxy_is_also_an_error(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.ERROR)

    with pytest.raises(StorageUnavailableError):
        tasks(lambda r: httpx.Response(502, text="<html>", request=r)).get(TASK.id)

    assert "code=502" in caplog.text


def test_id_that_is_not_valid_makes_no_request() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("There must be no request")

    assert tasks(handler).get("dentista") is None
    tasks(handler).delete("dentista", NOW)
