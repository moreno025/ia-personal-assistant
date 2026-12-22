"""Configuration of the API, read from environment variables."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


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
