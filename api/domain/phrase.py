"""The phrases of the user, their rules and how the one of each day is drawn."""

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from random import Random

MAX_PHRASES = 500
MAX_TEXT_LENGTH = 160
MAX_AUTHOR_LENGTH = 60
MAX_WORK_LENGTH = 100
QUOTATION_MARKS = ("«»", "“”", '""')


class InvalidPhraseReason(StrEnum):
    """Rule of the phrases that is not met."""

    BLANK = "blank"
    TOO_LONG = "too_long"
    REPEATED = "repeated"
    FULL = "full"
    NO_ENGLISH = "no_english"


class InvalidPhraseError(Exception):
    """A rule of the phrases is not met."""

    def __init__(self, reason: InvalidPhraseReason) -> None:
        super().__init__(reason.value)
        self.reason = reason


@dataclass(frozen=True)
class Wording:
    """A phrase in one language, with its author and its work if they are known.

    Each value is kept in one line, and the text without outer quotation marks.
    """

    text: str
    author: str | None = None
    work: str | None = None

    def __post_init__(self) -> None:
        # A frozen dataclass does not allow self.text = ...
        object.__setattr__(self, "text", _without_quotation_marks(self.text))
        object.__setattr__(self, "author", _in_one_line(self.author or "") or None)
        object.__setattr__(self, "work", _in_one_line(self.work or "") or None)
        if not self.text:
            raise InvalidPhraseError(InvalidPhraseReason.BLANK)
        if (
            len(self.text) > MAX_TEXT_LENGTH
            or len(self.author or "") > MAX_AUTHOR_LENGTH
            or len(self.work or "") > MAX_WORK_LENGTH
        ):
            raise InvalidPhraseError(InvalidPhraseReason.TOO_LONG)


@dataclass(frozen=True)
class Phrase:
    """A phrase as the user wrote it, and its English version if it has one."""

    id: str
    original: Wording
    english: Wording | None = None
    shown_on: dt.date | None = None

    def says_the_same_as(self, other: "Phrase") -> bool:
        """Tell whether both have the same original text, ignoring capital letters."""
        return self.original.text.casefold() == other.original.text.casefold()


def draw(phrases: Sequence[Phrase], today: dt.date) -> Phrase | None:
    """Choose the phrase of a day, always the same one for the same phrases.

    Those never shown go first. Without them, it is one of the half that has gone
    longest without being shown. The phrases must come from oldest to newest.
    """
    candidates = [phrase for phrase in phrases if phrase.shown_on is None]
    if not candidates:
        by_day = sorted(phrases, key=lambda phrase: phrase.shown_on or dt.date.min)
        candidates = by_day[: (len(by_day) + 1) // 2]
    if not candidates:
        return None
    return Random(today.toordinal()).choice(candidates)


def _in_one_line(text: str) -> str:
    return " ".join(text.split())


def _without_quotation_marks(text: str) -> str:
    text = _in_one_line(text)
    while any(_surround(marks, text) for marks in QUOTATION_MARKS):
        text = text[1:-1].strip()
    return text


def _surround(marks: str, text: str) -> bool:
    """Tell whether the first mark is closed by the last one, as in «a «b» c»."""
    opening, closing = marks[0], marks[1]
    if len(text) < 2 or text[0] != opening or text[-1] != closing:
        return False
    inside = text[1:-1]
    if opening == closing:
        return opening not in inside
    depth = 1
    for character in inside:
        depth += (character == opening) - (character == closing)
        if depth == 0:
            return False
    return True
