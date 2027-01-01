"""Configuration of the API, read from environment variables."""

import re
from base64 import urlsafe_b64decode
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID
from zoneinfo import ZoneInfo

from cryptography.hazmat.primitives.asymmetric import ec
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


def check_vapid_private_key(key: SecretStr) -> SecretStr:
    """Reject a key that could not sign, without repeating it."""
    value = key.get_secret_value()
    try:
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", value):
            raise ValueError
        number = int.from_bytes(urlsafe_b64decode(f"{value}="))
        ec.derive_private_key(number, ec.SECP256R1())
    except ValueError:
        raise ValueError("must be a VAPID private key of 43 characters") from None
    return key


def check_vapid_contact(contact: str) -> str:
    """Accept only what py-vapid can sign: it rejects an address with a path."""
    domain = r"[\w-]+(\.[\w-]+)+"
    pattern = rf"mailto:[^@\s]+@{domain}|https://{domain}"
    if not re.fullmatch(pattern, contact, re.ASCII):
        raise ValueError("must be mailto: and an email, or https:// without a path")
    return contact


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
    vapid_private_key: Annotated[SecretStr, AfterValidator(check_vapid_private_key)]
    vapid_contact: Annotated[str, AfterValidator(check_vapid_contact)]
