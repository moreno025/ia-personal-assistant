"""Test what the model reads about the settings."""

import datetime as dt
from dataclasses import replace

import pytest

from application.settings_text import CORRECTIONS_HEADING, TONES, describe_settings
from domain.settings import AssistantSettings, Casualness, Language, Level

ENGLISH = AssistantSettings(Language.ENGLISH, True, {Language.ENGLISH: Level.B1})


@pytest.mark.parametrize("casualness", list(Casualness))
def test_only_the_chosen_tone_is_described(casualness: Casualness) -> None:
    text = describe_settings(replace(ENGLISH, casualness=casualness))

    assert [tone for tone in Casualness if TONES[tone] in text] == [casualness]


def test_time_of_the_review_is_described() -> None:
    text = describe_settings(replace(ENGLISH, review_time=dt.time(18)))

    assert "Nightly review: every day at 18:00" in text


def test_corrections_come_with_their_rules_and_the_level() -> None:
    text = describe_settings(ENGLISH)

    assert "Language: English" in text
    assert "level B1" in text
    assert CORRECTIONS_HEADING in text
    assert "mistakes in English" in text
    assert "never more" in text


@pytest.mark.parametrize(
    ("settings", "practice"),
    [
        (AssistantSettings(), "off"),
        (replace(ENGLISH, practice=False), "off"),
        (replace(ENGLISH, language=Language.SPANISH), "paused"),
        (replace(ENGLISH, language=Language.FRENCH), "level of French is not known"),
    ],
)
def test_without_corrections_their_rules_are_not_included(
    settings: AssistantSettings, practice: str
) -> None:
    text = describe_settings(settings)

    assert CORRECTIONS_HEADING not in text
    assert "B1" not in text
    assert practice in text
    assert "Do not correct" in text
