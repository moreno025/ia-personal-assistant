"""Test that every place that stores the settings behaves in the same way."""

import datetime as dt
from collections.abc import Callable
from dataclasses import replace
from uuid import UUID

import pytest
from postgrest import SyncPostgrestClient

from adapters.outbound.memory_settings import MemorySettings
from adapters.outbound.supabase_settings import SupabaseSettings
from application.settings import SettingsRepository
from domain.settings import AssistantSettings, Casualness, Language, Level

SETTINGS = AssistantSettings(
    Language.FRENCH,
    True,
    {Language.ENGLISH: Level.B2, Language.FRENCH: Level.A1},
    Casualness.UNFILTERED,
    dt.time(18, 15),
)


@pytest.fixture(params=["memory", pytest.param("supabase", marks=pytest.mark.database)])
def settings(request: pytest.FixtureRequest) -> SettingsRepository:
    if request.param == "memory":
        return MemorySettings()
    user_id = request.getfixturevalue("new_user")()
    return SupabaseSettings(request.getfixturevalue("supabase"), user_id)


def test_there_are_no_settings_before_the_first_change(
    settings: SettingsRepository,
) -> None:
    assert settings.get() is None


@pytest.mark.parametrize("saved", [SETTINGS, AssistantSettings()])
def test_every_value_is_kept(
    settings: SettingsRepository, saved: AssistantSettings
) -> None:
    settings.save(saved)

    assert settings.get() == saved


def test_saving_again_replaces_everything(settings: SettingsRepository) -> None:
    settings.save(SETTINGS)
    changed = replace(SETTINGS, practice=False, levels={Language.ITALIAN: Level.C2})

    settings.save(changed)

    assert settings.get() == changed


@pytest.mark.database
def test_settings_of_another_user_are_not_read_or_changed(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    owner = SupabaseSettings(supabase, new_user())
    other = SupabaseSettings(supabase, new_user())
    owner.save(SETTINGS)

    assert other.get() is None
    other.save(AssistantSettings())
    assert owner.get() == SETTINGS
