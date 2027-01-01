"""Test the rules of the settings and the use case that changes them."""

import datetime as dt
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
        Language.SPANISH, False, {}, Casualness.BUDDY, dt.time(22, 30)
    )


def test_only_what_is_mentioned_changes_and_it_is_saved() -> None:
    repository = MemorySettings(ENGLISH)

    changed = Preferences(repository).change({"casualness": Casualness.FORMAL})

    assert changed == replace(ENGLISH, casualness=Casualness.FORMAL)
    assert repository.get() == changed


@pytest.mark.parametrize(
    "time", [dt.time(18), dt.time(18, 15), dt.time(22, 45), dt.time(23)]
)
def test_review_can_be_at_any_quarter_between_the_limits(time: dt.time) -> None:
    assert ENGLISH.changed({"review_time": time}) == replace(ENGLISH, review_time=time)


@pytest.mark.parametrize(
    "time",
    [
        dt.time(17, 45),
        dt.time(17, 59),
        dt.time(23, 1),
        dt.time(23, 15),
        dt.time(0),
        dt.time(21, 10),
        dt.time(21, 15, 1),
    ],
)
def test_any_other_review_time_is_rejected_and_nothing_is_saved(time: dt.time) -> None:
    repository = MemorySettings(ENGLISH)

    with pytest.raises(InvalidSettingsError, match="from 18:00 to 23:00"):
        Preferences(repository).change(
            {"casualness": Casualness.FORMAL, "review_time": time}
        )

    assert repository.get() == ENGLISH


def test_rejected_change_saves_nothing() -> None:
    repository = MemorySettings()

    with pytest.raises(InvalidSettingsError):
        Preferences(repository).change(
            {"casualness": Casualness.FORMAL, "level": Level.B1}
        )

    assert repository.get() is None
