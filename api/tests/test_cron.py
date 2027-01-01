"""Test the scheduled work through the function that Vercel registers."""

import asyncio
import datetime as dt
import runpy
import sys
import traceback
from collections.abc import Iterator
from pathlib import Path

import pytest
from vercel.schedules import (
    RegisteredSchedule,
    ScheduleMetadata,
    get_registered_schedules,
)

import cron
from application.nightly_review import NightlyReview
from config import Settings
from domain.settings import AssistantSettings, InvalidSettingsError

CONFIGURATION = {
    "APP_ENV": "development",
    "ANTHROPIC_API_KEY": "test-key",
    "CHAT_MODEL": "test-model",
    "TIME_ZONE": "Europe/Madrid",
    "SUPABASE_URL": "https://project.example",
    "SUPABASE_SECRET_KEY": "test-secret",
    "USER_ID": "00000000-0000-4000-8000-00000000000a",
    "VAPID_PRIVATE_KEY": "AQEB" * 10 + "AQE",
    "VAPID_CONTACT": "https://app.example",
}


@pytest.fixture(autouse=True)
def configuration(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Ignore the real api/.env and define valid values, with fake keys."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name, value in CONFIGURATION.items():
        monkeypatch.setenv(name, value)
    # main.py reads the configuration when it is imported.
    sys.modules.pop("main", None)
    yield
    sys.modules.pop("main", None)


@pytest.fixture
def runs(monkeypatch: pytest.MonkeyPatch) -> list[dt.datetime]:
    """Replace the review, and return the instants at which it is run."""
    instants: list[dt.datetime] = []
    monkeypatch.setattr(NightlyReview, "run", lambda _, now: instants.append(now))
    return instants


def registered() -> RegisteredSchedule:
    (schedule,) = get_registered_schedules()
    return schedule


def run_schedule() -> None:
    """Run the only registered schedule as Vercel does."""
    metadata = ScheduleMetadata(
        schedule_id="sch_1",
        execution_id="exe_1",
        name=f"nightly.{registered().name}",
        namespace="default",
        scheduled_at=dt.datetime(2030, 1, 1, 21, 30, tzinfo=dt.UTC),
        source="static",
        expression=str(registered().cron),
    )
    asyncio.run(registered().run(metadata))


def test_schedule_runs_the_review_now_in_the_time_zone_of_the_user(
    runs: list[dt.datetime], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", "production")

    run_schedule()

    [now] = runs
    assert str(now.tzinfo) == "Europe/Madrid"
    assert abs(dt.datetime.now(dt.UTC) - now) < dt.timedelta(minutes=1)


def test_missing_variable_fails_with_its_name_only(
    runs: list[dt.datetime], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SUPABASE_URL")
    monkeypatch.setenv("TIME_ZONE", "private")

    with pytest.raises(cron.ScheduledWorkError) as failure:
        run_schedule()

    assert str(failure.value) == "Configuration: supabase_url, time_zone"
    assert runs == []
    assert "private" not in "".join(traceback.format_exception(failure.value))


def test_failure_of_the_review_fails_the_run_without_its_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(_: NightlyReview, now: dt.datetime) -> None:
        raise ValueError("private")

    monkeypatch.setattr(NightlyReview, "run", fail)

    with pytest.raises(cron.ScheduledWorkError) as failure:
        run_schedule()

    assert str(failure.value) == "Review: ValueError"
    assert "private" not in "".join(traceback.format_exception(failure.value))


def test_time_of_today_can_be_chosen_in_development(runs: list[dt.datetime]) -> None:
    cron.run_review(dt.time(22, 30))

    [now] = runs
    assert (f"{now:%H:%M}", str(now.tzinfo)) == ("22:30", "Europe/Madrid")


def test_time_cannot_be_chosen_in_production(
    runs: list[dt.datetime], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", "production")

    with pytest.raises(cron.ScheduledWorkError, match="only be chosen in development"):
        cron.run_review(dt.time(22, 30))

    assert runs == []


def test_every_allowed_time_has_a_run_and_three_more_to_recover() -> None:
    minutes, hours, *days = str(registered().cron).split()
    first, last = map(int, hours.split("-"))
    step = int(minutes.removeprefix("*/"))
    runs = [
        dt.time(hour, minute)
        for hour in range(first, last + 1)
        for minute in range(0, 60, step)
    ]
    allowed = []
    for minute_of_day in range(24 * 60):
        time = dt.time(*divmod(minute_of_day, 60))
        try:
            AssistantSettings().changed({"review_time": time})
        except InvalidSettingsError:
            continue
        allowed.append(time)

    assert days == ["*", "*", "*"]
    assert registered().timezone == "Europe/Madrid"
    assert len(allowed) == 21
    for time in allowed:
        assert time in runs
        assert len([run for run in runs if run >= time]) >= 4


def test_the_build_can_import_it_without_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in CONFIGURATION:
        monkeypatch.delenv(name)
    # Registering the same name twice is an error of the package.
    monkeypatch.setattr("vercel.schedules.schedule", lambda **_: lambda run: run)

    module = runpy.run_path(str(Path(cron.__file__)))

    assert "review" in module
