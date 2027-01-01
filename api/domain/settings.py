"""How the assistant talks to the user, and the rules of its settings."""

import datetime as dt
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import TypedDict

FIRST_REVIEW_TIME = dt.time(18)
LAST_REVIEW_TIME = dt.time(23)
REVIEW_STEP_MINUTES = 15


class Language(StrEnum):
    """Language of the replies."""

    SPANISH = "es"
    ENGLISH = "en"
    FRENCH = "fr"
    ITALIAN = "it"


class Level(StrEnum):
    """Level of the user in a language that they practice."""

    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"
    C1 = "C1"
    C2 = "C2"


class Casualness(StrEnum):
    """Tone of the replies."""

    FORMAL = "formal"
    BUDDY = "buddy"
    UNFILTERED = "unfiltered"


class InvalidSettingsError(Exception):
    """A rule of the settings is not met. The message explains which one."""


class SettingsChange(TypedDict, total=False):
    """What changes in the settings. A missing key keeps the value.

    The level is the one of the language that results from the change.
    """

    language: Language
    practice: bool
    level: Level
    casualness: Casualness
    review_time: dt.time


@dataclass(frozen=True)
class AssistantSettings:
    """The preferences of the user, which start with these values."""

    language: Language = Language.SPANISH
    practice: bool = False
    levels: Mapping[Language, Level] = field(default_factory=dict)
    casualness: Casualness = Casualness.BUDDY
    review_time: dt.time = dt.time(22, 30)

    @property
    def level(self) -> Level | None:
        """Return the level of the current language, if it is known."""
        return self.levels.get(self.language)

    @property
    def practicing(self) -> bool:
        """Tell whether the replies are in a language that the user practices."""
        return self.practice and self.language is not Language.SPANISH

    @property
    def corrects(self) -> bool:
        """Tell whether the mistakes of the user are corrected."""
        return self.practicing and self.level is not None

    def changed(self, change: SettingsChange) -> "AssistantSettings":
        """Return the settings after a change, or raise InvalidSettingsError."""
        language = change.get("language", self.language)
        levels = dict(self.levels)
        if "level" in change:
            if language is Language.SPANISH:
                raise InvalidSettingsError(
                    "Spanish has no level: a level needs a language to practice"
                )
            levels[language] = change["level"]
        if "review_time" in change and not _is_review_time(change["review_time"]):
            raise InvalidSettingsError(
                f"The nightly review can be at any quarter of an hour from "
                f"{FIRST_REVIEW_TIME:%H:%M} to {LAST_REVIEW_TIME:%H:%M}"
            )
        return replace(
            self,
            language=language,
            practice=change.get("practice", self.practice),
            levels=levels,
            casualness=change.get("casualness", self.casualness),
            review_time=change.get("review_time", self.review_time),
        )


def _is_review_time(time: dt.time) -> bool:
    return (
        FIRST_REVIEW_TIME <= time <= LAST_REVIEW_TIME
        and time.minute % REVIEW_STEP_MINUTES == 0
        and time == time.replace(second=0, microsecond=0)
    )
