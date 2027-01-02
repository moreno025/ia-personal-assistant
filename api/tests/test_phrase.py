"""Test the rules of the phrases, the draw and the use case."""

import datetime as dt
from dataclasses import replace
from zoneinfo import ZoneInfo

import pytest

from adapters.outbound.memory_phrases import MemoryPhrases
from application.phrases import PhraseChanges, PhraseNotFoundError, Phrases
from domain.phrase import (
    MAX_PHRASES,
    InvalidPhraseError,
    InvalidPhraseReason,
    Phrase,
    Wording,
    draw,
)

TODAY = dt.date(2030, 1, 15)
NOON = dt.datetime(2030, 1, 15, 12, tzinfo=ZoneInfo("Europe/Madrid"))


def phrases(count: int, *, shown: bool = False) -> list[Phrase]:
    """Create phrases, the first one shown the longest ago if `shown`."""
    return [
        Phrase(
            str(number),
            Wording(f"Phrase {number}"),
            shown_on=TODAY - dt.timedelta(days=count - number) if shown else None,
        )
        for number in range(count)
    ]


def use_case(known: list[Phrase], now: dt.datetime = NOON) -> Phrases:
    return Phrases(MemoryPhrases(known), lambda: now)


def test_longest_values_are_accepted() -> None:
    assert Wording("x" * 160, "y" * 60, "z" * 100)


@pytest.mark.parametrize(
    ("text", "author", "work"), [(161, 0, 0), (1, 61, 0), (1, 0, 101)]
)
def test_longer_values_are_rejected(text: int, author: int, work: int) -> None:
    with pytest.raises(InvalidPhraseError) as error:
        Wording("x" * text, "y" * author, "z" * work)
    assert error.value.reason is InvalidPhraseReason.TOO_LONG


@pytest.mark.parametrize("text", ["", " \n\t ", "«»", '" "'])
def test_blank_text_is_rejected(text: str) -> None:
    with pytest.raises(InvalidPhraseError) as error:
        Wording(text, "Someone")
    assert error.value.reason is InvalidPhraseReason.BLANK


def test_values_are_kept_in_one_line_and_blank_ones_are_none() -> None:
    wording = Wording(" Una\n  frase ", " Ana   Ruiz ", "  ")

    assert wording == Wording("Una frase", "Ana Ruiz", None)


@pytest.mark.parametrize(
    ("written", "saved"),
    [
        ("«Una frase»", "Una frase"),
        (" “Una frase” ", "Una frase"),
        ('"Una frase"', "Una frase"),
        ("« Una frase »", "Una frase"),
        ("«“Una frase”»", "Una frase"),
        ("«Dijo «sí» y se fue»", "Dijo «sí» y se fue"),
        ("«Sí» no es «no»", "«Sí» no es «no»"),
        ('"Sí" no es "no"', '"Sí" no es "no"'),
        ("Dijo «sí»", "Dijo «sí»"),
        ("'Tis the time for givin'", "'Tis the time for givin'"),
        ('"', '"'),
    ],
)
def test_only_quotation_marks_around_the_whole_text_are_removed(
    written: str, saved: str
) -> None:
    assert Wording(written).text == saved


def test_limit_does_not_count_the_outer_quotation_marks() -> None:
    assert len(Wording(f"«{'x' * 160}»").text) == 160


def test_same_text_ignores_capital_letters_spaces_and_the_author() -> None:
    phrase = Phrase("1", Wording("Una  FRASE", "Ana"))

    assert phrase.says_the_same_as(Phrase("2", Wording(" una frase", "Blas")))
    assert not phrase.says_the_same_as(Phrase("2", Wording("Otra frase", "Ana")))


def test_nothing_is_drawn_without_phrases() -> None:
    assert draw([], TODAY) is None


def test_only_phrase_is_drawn_every_day() -> None:
    [only] = phrases(1, shown=True)

    assert draw([only], TODAY) == only


def test_with_two_phrases_the_one_shown_before_is_drawn() -> None:
    older, newer = phrases(2, shown=True)

    assert draw([newer, older], TODAY) == older


def days(count: int) -> list[dt.date]:
    return [TODAY + dt.timedelta(days=day) for day in range(count)]


@pytest.mark.parametrize(("count", "half"), [(5, 3), (50, 25)])
def test_any_of_the_older_half_can_be_drawn_and_no_other(count: int, half: int) -> None:
    known = phrases(count, shown=True)

    drawn = {phrase.id for day in days(500) if (phrase := draw(known, day))}

    assert drawn == {phrase.id for phrase in known[:half]}


def test_those_never_shown_go_first() -> None:
    new = [Phrase("new 1", Wording("New 1")), Phrase("new 2", Wording("New 2"))]

    drawn = {
        phrase.id
        for day in days(100)
        if (phrase := draw([*phrases(10, shown=True), *new], day))
    }

    assert drawn == {"new 1", "new 2"}


def test_same_day_and_phrases_give_the_same_result() -> None:
    assert draw(phrases(50), TODAY) == draw(phrases(50), TODAY)


@pytest.mark.parametrize("count", [3, 50])
def test_200_days_in_a_row_without_a_close_repetition(count: int) -> None:
    repository = MemoryPhrases(phrases(count, shown=True))
    shown: list[str] = []

    for day in days(200):
        at = dt.datetime.combine(day, dt.time(9))
        phrase = Phrases(repository, lambda at=at: at).of_today()  # type: ignore[misc]
        assert phrase is not None
        assert phrase.id not in shown[-(count // 2) :]
        shown.append(phrase.id)

    assert set(shown) == {phrase.id for phrase in phrases(count)}


def test_phrase_500_is_saved_and_501_is_not() -> None:
    full = use_case(phrases(MAX_PHRASES - 1))
    added = full.add("«Una frase»", "Ana", " ")
    before = full.all()

    with pytest.raises(InvalidPhraseError) as error:
        full.add("Otra frase")

    assert error.value.reason is InvalidPhraseReason.FULL
    assert added == replace(added, original=Wording("Una frase", "Ana"))
    assert len(before) == MAX_PHRASES
    assert before[-1] == added
    assert full.all() == before


@pytest.mark.parametrize("count", [1, MAX_PHRASES])
def test_repeated_text_is_rejected_even_when_full(count: int) -> None:
    some = use_case(phrases(count))

    with pytest.raises(InvalidPhraseError) as error:
        some.add("PHRASE  0", "Another author")

    assert error.value.reason is InvalidPhraseReason.REPEATED
    assert len(some.all()) == count


def test_correcting_is_possible_when_full_and_keeps_the_rest() -> None:
    full = use_case(phrases(MAX_PHRASES, shown=True))
    full.correct("3", {"author": "Ana"})

    corrected = full.correct("3", {"text": "New text"})

    assert corrected.original == Wording("New text", "Ana")
    assert corrected.shown_on == phrases(MAX_PHRASES, shown=True)[3].shown_on
    assert full.all()[3] == corrected
    assert full.correct("3", {"author": None}).original == Wording("New text")


def test_correction_cannot_repeat_another_phrase() -> None:
    some = use_case(phrases(2))

    with pytest.raises(InvalidPhraseError) as error:
        some.correct("0", {"text": "phrase 1"})

    assert error.value.reason is InvalidPhraseReason.REPEATED
    assert some.all() == phrases(2)


TWO_VERSIONS = Phrase(
    "1", Wording("Una frase", "Ana", "Obra"), Wording("A phrase", "Ana", "Work")
)


@pytest.mark.parametrize(
    ("changes", "original", "english"),
    [
        (
            {"english": {"text": "One phrase"}},
            TWO_VERSIONS.original,
            Wording("One phrase", "Ana", "Work"),
        ),
        ({"work": None}, Wording("Una frase", "Ana"), TWO_VERSIONS.english),
        (
            {"text": "Otra", "english": {"author": None}},
            Wording("Otra", "Ana", "Obra"),
            Wording("A phrase", None, "Work"),
        ),
    ],
)
def test_correcting_one_version_does_not_change_the_other(
    changes: PhraseChanges, original: Wording, english: Wording
) -> None:
    corrected = use_case([TWO_VERSIONS]).correct("1", changes)

    assert (corrected.original, corrected.english) == (original, english)


def test_english_version_cannot_be_added_to_a_phrase_without_it() -> None:
    some = use_case(phrases(1))

    with pytest.raises(InvalidPhraseError) as error:
        some.correct("0", {"text": "Changed", "english": {"text": "English"}})

    assert error.value.reason is InvalidPhraseReason.NO_ENGLISH
    assert some.all() == phrases(1)


def test_deleted_phrase_does_not_come_back_when_correcting_it() -> None:
    some = use_case(phrases(2))
    some.delete("0")

    with pytest.raises(PhraseNotFoundError):
        some.correct("0", {"text": "Back"})
    with pytest.raises(PhraseNotFoundError):
        some.delete("0")

    assert some.all() == phrases(2)[1:]


def test_phrase_deleted_while_it_is_corrected_does_not_come_back() -> None:
    class DeletedMeanwhile(MemoryPhrases):
        def replace(self, phrase: Phrase) -> bool:
            self.delete(phrase.id)
            return super().replace(phrase)

    some = Phrases(DeletedMeanwhile(phrases(1)), lambda: NOON)

    with pytest.raises(PhraseNotFoundError):
        some.correct("0", {"text": "Changed"})
    assert some.all() == []


def test_without_phrases_there_is_none_today() -> None:
    assert use_case([]).of_today() is None


def test_phrase_stays_the_same_all_day_and_changes_at_midnight() -> None:
    now = dt.datetime(2030, 1, 15, 0, 0, tzinfo=ZoneInfo("Europe/Madrid"))
    some = Phrases(MemoryPhrases(phrases(10)), lambda: now)
    first = some.of_today()
    assert first is not None
    assert first.shown_on == TODAY

    now = now.replace(hour=23, minute=59)
    some.add("Added during the day")
    some.correct(first.id, {"author": "Ana"})
    last = some.of_today()
    now += dt.timedelta(minutes=1)
    next_day = some.of_today()

    assert last == replace(first, original=replace(first.original, author="Ana"))
    assert next_day is not None
    assert next_day.id != first.id
    assert next_day.shown_on == TODAY + dt.timedelta(days=1)


def test_another_one_is_chosen_if_the_one_of_today_is_deleted() -> None:
    some = use_case(phrases(3))
    first = some.of_today()
    assert first is not None
    some.delete(first.id)

    second = some.of_today()

    assert second is not None
    assert second.id != first.id
    assert some.of_today() == second


@pytest.mark.parametrize("count", [1, 3])
def test_phrase_deleted_during_the_draw_is_not_shown(count: int) -> None:
    deleted: list[str] = []

    class DeletedMeanwhile(MemoryPhrases):
        def mark_shown(self, phrase_id: str, day: dt.date) -> bool:
            if not deleted:
                deleted.append(phrase_id)
                self.delete(phrase_id)
            return super().mark_shown(phrase_id, day)

    some = Phrases(DeletedMeanwhile(phrases(count)), lambda: NOON)

    phrase = some.of_today()

    assert len(some.all()) == count - 1
    if count == 1:
        assert phrase is None
    else:
        assert phrase in some.all()
