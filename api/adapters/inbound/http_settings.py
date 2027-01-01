"""HTTP adapter: the endpoints that read and change the settings of the assistant."""

import datetime as dt
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated, TypedDict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, PlainSerializer, with_config

from application.settings import Preferences
from application.storage import StorageUnavailableError
from application.tool_base import HourAndMinute
from domain.settings import (
    AssistantSettings,
    Casualness,
    InvalidSettingsError,
    Language,
    Level,
)


@with_config(extra="forbid")
class ChangeRequest(TypedDict, total=False):
    """Body of PATCH /settings. What is not sent stays the same.

    The level is the one of the language that results from the change.
    """

    language: Language
    practice: bool
    level: Level
    casualness: Casualness
    review_time: HourAndMinute


class SettingsResponse(BaseModel):
    """All the settings of the assistant."""

    language: Language
    practice: bool
    levels: dict[Language, Level]
    casualness: Casualness
    review_time: Annotated[
        dt.time, PlainSerializer(lambda time: f"{time:%H:%M}", return_type=str)
    ]


def create_settings_router(preferences: Preferences) -> APIRouter:
    """Create the endpoints of the settings, which do not check the session."""
    router = APIRouter()

    @router.get("/settings")
    def read_settings() -> SettingsResponse:
        with _http_errors():
            return _to_response(preferences.current())

    @router.patch("/settings")
    def change_settings(change: ChangeRequest) -> SettingsResponse:
        """Change some settings and return all of them."""
        with _http_errors():
            return _to_response(preferences.change(change))

    return router


@contextmanager
def _http_errors() -> Iterator[None]:
    try:
        yield
    except InvalidSettingsError as error:
        raise HTTPException(422, str(error)) from error
    except StorageUnavailableError as error:
        raise HTTPException(503, "The settings are not available") from error


def _to_response(settings: AssistantSettings) -> SettingsResponse:
    return SettingsResponse.model_validate(settings, from_attributes=True)
