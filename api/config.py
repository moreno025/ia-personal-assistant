"""Configuration of the API, read from environment variables."""

from pathlib import Path
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import BeforeValidator, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def parse_time_zone(name: str) -> ZoneInfo:
    """Find a time zone, or fail without repeating the value received."""
    try:
        return ZoneInfo(name)
    except (KeyError, ValueError, OSError):
        raise ValueError("must be an IANA time zone, like Europe/Madrid") from None


class Settings(BaseSettings):
    """Values the API needs to start. Creating it fails if any is not valid."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent / ".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
    )

    app_env: Literal["development", "production"]
    anthropic_api_key: SecretStr = Field(min_length=1)
    chat_model: str = Field(min_length=1)
    time_zone: Annotated[ZoneInfo, BeforeValidator(parse_time_zone)]
