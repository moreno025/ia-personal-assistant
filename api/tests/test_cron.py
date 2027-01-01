"""Test the scheduled work through the function that Vercel registers."""

import asyncio
import datetime as dt
import logging
import runpy
import traceback
from pathlib import Path

import httpx
import pytest
from vercel.schedules import ScheduleMetadata, get_registered_schedules

import cron
from adapters.outbound.supabase_client import create_supabase_client
from config import Settings

USER_ID = "00000000-0000-4000-8000-00000000000a"
CONFIGURATION = {
    "APP_ENV": "production",
    "ANTHROPIC_API_KEY": "test-key",
    "CHAT_MODEL": "test-model",
    "TIME_ZONE": "Europe/Madrid",
    "SUPABASE_URL": "https://project.example",
    "SUPABASE_SECRET_KEY": "test-secret",
    "USER_ID": USER_ID,
}
ROW = {
    "language": "es",
    "practice": False,
    "levels": {},
    "casualness": "buddy",
}
PRIVATE = (*CONFIGURATION.values(), "project.example", "buddy", "private")


@pytest.fixture(autouse=True)
def configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ignore the real api/.env and define valid values, with fake keys."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name, value in CONFIGURATION.items():
        monkeypatch.setenv(name, value)


def answer_with(
    monkeypatch: pytest.MonkeyPatch, status: int, body: object
) -> list[httpx.Request]:
    """Replace Supabase with a fixed response, and return what it receives."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status, json=body, request=request)

    monkeypatch.setattr(
        cron,
        "create_supabase_client",
        lambda url, secret_key: create_supabase_client(
            url, secret_key, httpx.MockTransport(handler)
        ),
    )
    return requests


def run_schedule() -> None:
    """Run the only registered schedule as Vercel does."""
    (registered,) = get_registered_schedules()
    metadata = ScheduleMetadata(
        schedule_id="sch_1",
        execution_id="exe_1",
        name=f"nightly.{registered.name}",
        namespace="default",
        scheduled_at=dt.datetime(2027, 1, 1, 21, 30, tzinfo=dt.UTC),
        source="static",
        expression=str(registered.cron),
    )
    asyncio.run(registered.run(metadata))


def test_a_good_run_says_that_each_step_worked(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    requests = answer_with(monkeypatch, 200, [ROW])
    caplog.set_level(logging.INFO)

    run_schedule()

    assert [request.method for request in requests] == ["GET"]
    assert "the configuration works" in caplog.text
    assert "the database works" in caplog.text
    for private in PRIVATE:
        assert private not in caplog.text


def test_a_missing_variable_fails_with_its_name_only(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    requests = answer_with(monkeypatch, 200, [ROW])
    monkeypatch.delenv("SUPABASE_URL")
    monkeypatch.setenv("TIME_ZONE", "private")
    caplog.set_level(logging.INFO)

    with pytest.raises(cron.ScheduledWorkError) as failure:
        run_schedule()

    assert str(failure.value) == "Configuration: supabase_url, time_zone"
    assert requests == []
    assert "works" not in caplog.text
    shown = caplog.text + "".join(traceback.format_exception(failure.value))
    for private in PRIVATE:
        assert private not in shown


@pytest.mark.parametrize(
    ("status", "body", "reason"),
    [
        (500, {"code": "XX000", "message": "private"}, "StorageUnavailableError"),
        (200, [ROW | {"language": "private"}], "ValidationError"),
    ],
)
def test_a_failure_of_the_database_fails_the_run(
    status: int,
    body: object,
    reason: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    answer_with(monkeypatch, status, body)
    caplog.set_level(logging.INFO)

    with pytest.raises(cron.ScheduledWorkError) as failure:
        run_schedule()

    assert str(failure.value) == f"Database: {reason}"
    assert "the database works" not in caplog.text
    shown = caplog.text + "".join(traceback.format_exception(failure.value))
    for private in PRIVATE:
        assert private not in shown


def test_the_build_can_import_it_without_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in CONFIGURATION:
        monkeypatch.delenv(name)
    # Registering the same name twice is an error of the package.
    monkeypatch.setattr("vercel.schedules.schedule", lambda **_: lambda run: run)

    module = runpy.run_path(str(Path(cron.__file__)))

    assert "review" in module
