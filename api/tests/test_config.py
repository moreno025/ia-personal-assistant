"""Test how the API reads and validates its configuration."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from config import Settings

API_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove the real variable, so that every test sets its own."""
    monkeypatch.delenv("APP_ENV", raising=False)


def write_env_file(folder: Path, content: str) -> Path:
    """Create a temporary file, so that no test reads the real api/.env."""
    env_file = folder / ".env"
    env_file.write_text(content, encoding="utf-8")
    return env_file


def test_reads_the_value_from_the_file(tmp_path: Path) -> None:
    env_file = write_env_file(tmp_path, "APP_ENV=production")

    assert Settings(_env_file=env_file).app_env == "production"


def test_default_file_does_not_depend_on_the_current_folder() -> None:
    assert Settings.model_config.get("env_file") == API_ROOT / ".env"


def test_environment_takes_precedence_over_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = write_env_file(tmp_path, "APP_ENV=development")
    monkeypatch.setenv("APP_ENV", "production")

    assert Settings(_env_file=env_file).app_env == "production"


def test_missing_value_is_rejected() -> None:
    with pytest.raises(ValidationError, match="app_env"):
        Settings(_env_file=None)


def test_value_not_allowed_is_rejected_without_revealing_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "wrong-value")

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)

    message = str(error.value)
    assert "app_env" in message
    assert "'development' or 'production'" in message
    assert "wrong-value" not in message


def test_example_file_is_valid_and_complete() -> None:
    example = API_ROOT / ".env.example"
    lines = example.read_text(encoding="utf-8").splitlines()
    variables = {line.split("=")[0].lower() for line in lines if "=" in line}

    assert variables == set(Settings.model_fields)
    assert Settings(_env_file=example).app_env == "development"
