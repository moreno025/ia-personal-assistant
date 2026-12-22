"""Configuration of the API, read from environment variables."""

from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import (
    AfterValidator,
    BeforeValidator,
    Field,
    SecretStr,
    StringConstraints,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


def parse_time_zone(name: str) -> ZoneInfo:
    """Find a time zone, or fail without repeating the value received."""
    try:
        return ZoneInfo(name)
    except (KeyError, ValueError, OSError):
        raise ValueError("must be an IANA time zone, like Europe/Madrid") from None


def check_supabase_url(url: str) -> str:
    """Reject an address that would send the key without encryption."""
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        host = None
    if not host or not (
        parts.scheme == "https"
        or (parts.scheme == "http" and host in ("127.0.0.1", "localhost"))
    ):
        raise ValueError("must start with https://, except in the local machine")
    return url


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
    supabase_url: Annotated[
        str, StringConstraints(min_length=1), AfterValidator(check_supabase_url)
    ]
    supabase_secret_key: SecretStr = Field(min_length=1)
    user_id: UUID
    time_zone: Annotated[ZoneInfo, BeforeValidator(parse_time_zone)]
