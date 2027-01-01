"""Test how the API reads and validates its configuration."""

from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from py_vapid import Vapid
from pydantic import ValidationError

from config import Settings

VAPID_KEY = "AQEB" * 10 + "AQE"
API_ROOT = Path(__file__).resolve().parent.parent
VALID = {
    "APP_ENV": "development",
    "ANTHROPIC_API_KEY": "test-key",
    "CHAT_MODEL": "test-model",
    "TIME_ZONE": "Europe/Madrid",
    "SUPABASE_URL": "https://project.example",
    "SUPABASE_SECRET_KEY": "test-secret",
    "USER_ID": "00000000-0000-4000-8000-00000000000a",
    "VAPID_PRIVATE_KEY": VAPID_KEY,
    "VAPID_CONTACT": "https://app.example",
}


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove the real variables, so that every test sets its own."""
    for variable in VALID:
        monkeypatch.delenv(variable, raising=False)


def write_env_file(folder: Path, **changes: str) -> Path:
    """Create a temporary file, so that no test reads the real api/.env."""
    env_file = folder / ".env"
    lines = [f"{name}={value}" for name, value in (VALID | changes).items()]
    env_file.write_text("\n".join(lines), encoding="utf-8")
    return env_file


def test_reads_the_values_from_the_file(tmp_path: Path) -> None:
    settings = Settings(_env_file=write_env_file(tmp_path, APP_ENV="production"))

    assert settings.app_env == "production"
    assert settings.anthropic_api_key.get_secret_value() == "test-key"
    assert settings.chat_model == "test-model"
    assert settings.time_zone == ZoneInfo("Europe/Madrid")
    assert settings.supabase_url == "https://project.example"


def test_default_file_does_not_depend_on_the_current_folder() -> None:
    assert Settings.model_config.get("env_file") == API_ROOT / ".env"


def test_environment_takes_precedence_over_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = write_env_file(tmp_path, APP_ENV="development")
    monkeypatch.setenv("APP_ENV", "production")

    assert Settings(_env_file=env_file).app_env == "production"


@pytest.mark.parametrize("variable", VALID)
def test_missing_value_is_rejected(
    variable: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name, value in VALID.items():
        if name != variable:
            monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError, match=variable.lower()):
        Settings(_env_file=None)


@pytest.mark.parametrize("variable", VALID)
def test_empty_value_is_rejected(variable: str, tmp_path: Path) -> None:
    env_file = write_env_file(tmp_path, **{variable: ""})

    with pytest.raises(ValidationError, match=variable.lower()):
        Settings(_env_file=env_file)


def test_value_not_allowed_is_rejected_without_revealing_any(tmp_path: Path) -> None:
    env_file = write_env_file(tmp_path, APP_ENV="wrong-value")

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=env_file)

    message = str(error.value)
    assert "app_env" in message
    assert "'development' or 'production'" in message
    assert "wrong-value" not in message
    assert "test-key" not in message


@pytest.mark.parametrize("name", ["Europe/Nowhere", "../secret", "Europe"])
def test_unknown_time_zone_is_rejected_without_revealing_it(
    name: str, tmp_path: Path
) -> None:
    env_file = write_env_file(tmp_path, TIME_ZONE=name)

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=env_file)

    message = str(error.value).replace("Europe/Madrid", "")
    assert "time_zone" in message
    assert name not in message


def test_key_is_hidden_when_printing_the_configuration(tmp_path: Path) -> None:
    settings = Settings(_env_file=write_env_file(tmp_path))

    assert "test-key" not in f"{settings!r} {settings}"
    assert "test-secret" not in f"{settings!r} {settings}"
    assert VAPID_KEY not in f"{settings!r} {settings}"


@pytest.mark.parametrize(
    "url", ["http://127.0.0.1:55321", "http://localhost:55321", "https://a.example"]
)
def test_encrypted_or_local_address_is_accepted(url: str, tmp_path: Path) -> None:
    settings = Settings(_env_file=write_env_file(tmp_path, SUPABASE_URL=url))

    assert settings.supabase_url == url


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("SUPABASE_URL", "http://example.com"),
        ("SUPABASE_URL", "http://127.0.0.1.example.com"),
        ("SUPABASE_URL", "http://127.0.0.1@example.com"),
        ("SUPABASE_URL", "ftp://localhost"),
        ("SUPABASE_URL", "project.example"),
        ("SUPABASE_URL", "https://[broken"),
        ("USER_ID", "someone"),
    ],
)
def test_wrong_database_values_are_rejected_without_revealing_them(
    variable: str, value: str, tmp_path: Path
) -> None:
    env_file = write_env_file(tmp_path, **{variable: value})

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=env_file)

    assert variable.lower() in str(error.value)
    assert value not in str(error.value)


@pytest.mark.parametrize("contact", ["mailto:ana@example.com", "https://app.example"])
def test_contact_that_the_library_can_sign_is_accepted(
    contact: str, tmp_path: Path
) -> None:
    settings = Settings(_env_file=write_env_file(tmp_path, VAPID_CONTACT=contact))
    vapid = Vapid.from_raw(settings.vapid_private_key.get_secret_value().encode())

    assert settings.vapid_contact == contact
    assert vapid.sign({"aud": "https://push.example", "sub": contact})


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("VAPID_PRIVATE_KEY", "short"),
        ("VAPID_PRIVATE_KEY", VAPID_KEY + "A"),
        ("VAPID_PRIVATE_KEY", VAPID_KEY[:-1] + "+"),
        ("VAPID_PRIVATE_KEY", "A" * 43),
        ("VAPID_PRIVATE_KEY", "_" * 42 + "8"),
        ("VAPID_CONTACT", "me"),
        ("VAPID_CONTACT", "ana@example.com"),
        ("VAPID_CONTACT", "mailto:ana"),
        ("VAPID_CONTACT", "http://app.example"),
        ("VAPID_CONTACT", "https://app.example/"),
    ],
)
def test_wrong_notification_values_are_rejected_without_revealing_them(
    variable: str, value: str, tmp_path: Path
) -> None:
    env_file = write_env_file(tmp_path, **{variable: value})

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=env_file)

    details = error.value.errors(include_url=False, include_input=False)
    assert [detail["loc"] for detail in details] == [(variable.lower(),)]
    assert value not in str(error.value)


def test_example_file_only_needs_the_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    example = API_ROOT / ".env.example"
    lines = example.read_text(encoding="utf-8").splitlines()
    variables = {
        line.split("=")[0].lower()
        for line in lines
        if "=" in line and not line.startswith("#")
    }

    assert variables == set(Settings.model_fields)
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=example)
    assert {detail["loc"][0] for detail in error.value.errors()} == {
        "anthropic_api_key",
        "supabase_secret_key",
        "vapid_private_key",
        "vapid_contact",
    }

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "test-secret")
    monkeypatch.setenv("VAPID_PRIVATE_KEY", VAPID_KEY)
    monkeypatch.setenv("VAPID_CONTACT", "https://app.example")
    settings = Settings(_env_file=example)
    assert settings.app_env == "development"
    assert settings.chat_model == "claude-sonnet-5-6"
    assert settings.time_zone == ZoneInfo("Europe/Madrid")
    assert settings.supabase_url == "http://127.0.0.1:55321"
