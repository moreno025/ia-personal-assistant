"""Test how the API reads and validates its configuration."""

from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from config import Settings

API_ROOT = Path(__file__).resolve().parent.parent
VALID = {
    "APP_ENV": "development",
    "ANTHROPIC_API_KEY": "test-key",
    "CHAT_MODEL": "test-model",
    "TIME_ZONE": "Europe/Madrid",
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


def test_example_file_only_needs_the_key(monkeypatch: pytest.MonkeyPatch) -> None:
    example = API_ROOT / ".env.example"
    lines = example.read_text(encoding="utf-8").splitlines()
    variables = {
        line.split("=")[0].lower()
        for line in lines
        if "=" in line and not line.startswith("#")
    }

    assert variables == set(Settings.model_fields)
    with pytest.raises(ValidationError, match="anthropic_api_key"):
        Settings(_env_file=example)

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    settings = Settings(_env_file=example)
    assert settings.app_env == "development"
    assert settings.chat_model == "claude-sonnet-5-6"
    assert settings.time_zone == ZoneInfo("Europe/Madrid")
