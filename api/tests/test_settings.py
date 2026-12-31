"""Test the rules of the settings and the use case that changes them."""

from dataclasses import replace

import pytest

from adapters.outbound.memory_settings import MemorySettings
from application.settings import Preferences
from domain.settings import (
    AssistantSettings,
    Casualness,
    InvalidSettingsError,
    Language,
    Level,
)

ENGLISH = AssistantSettings(
    Language.ENGLISH, True, {Language.ENGLISH: Level.B2}, Casualness.BUDDY
)


def test_each_language_keeps_its_level() -> None:
    french = ENGLISH.changed({"language": Language.FRENCH, "level": Level.A1})
    back = french.changed({"language": Language.ENGLISH})

    assert french.level is Level.A1
    assert back.level is Level.B2
    assert back.levels == {Language.ENGLISH: Level.B2, Language.FRENCH: Level.A1}


def test_level_of_a_language_can_change() -> None:
    assert ENGLISH.changed({"level": Level.C1}).levels == {Language.ENGLISH: Level.C1}
    assert ENGLISH.level is Level.B2


@pytest.mark.parametrize(
    "settings", [AssistantSettings(), replace(ENGLISH, language=Language.SPANISH)]
)
def test_spanish_has_no_level(settings: AssistantSettings) -> None:
    assert settings.level is None
    with pytest.raises(InvalidSettingsError, match="Spanish has no level"):
        settings.changed({"level": Level.B1})


def test_level_is_rejected_when_changing_to_spanish() -> None:
    with pytest.raises(InvalidSettingsError):
        ENGLISH.changed({"language": Language.SPANISH, "level": Level.B1})


@pytest.mark.parametrize(
    ("settings", "corrects"),
    [
        (ENGLISH, True),
        (replace(ENGLISH, practice=False), False),
        (replace(ENGLISH, language=Language.SPANISH), False),
        (replace(ENGLISH, language=Language.FRENCH), False),
        (replace(ENGLISH, levels={}), False),
    ],
)
def test_corrections_need_practice_another_language_and_its_level(
    settings: AssistantSettings, corrects: bool
) -> None:
    assert settings.corrects is corrects


def test_practice_pauses_in_spanish_and_comes_back() -> None:
    paused = ENGLISH.changed({"language": Language.SPANISH})

    assert not paused.corrects
    assert paused.changed({"language": Language.ENGLISH}) == ENGLISH


def test_first_use_has_the_default_values() -> None:
    assert Preferences(MemorySettings()).current() == AssistantSettings(
        Language.SPANISH, False, {}, Casualness.BUDDY
    )


def test_only_what_is_mentioned_changes_and_it_is_saved() -> None:
    repository = MemorySettings(ENGLISH)

    changed = Preferences(repository).change({"casualness": Casualness.FORMAL})

    assert changed == replace(ENGLISH, casualness=Casualness.FORMAL)
    assert repository.get() == changed


def test_rejected_change_saves_nothing() -> None:
    repository = MemorySettings()

    with pytest.raises(InvalidSettingsError):
        Preferences(repository).change(
            {"casualness": Casualness.FORMAL, "level": Level.B1}
        )

    assert repository.get() is None
