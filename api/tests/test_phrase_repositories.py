"""Test that every place that stores the phrases behaves in the same way."""

import datetime as dt
from collections.abc import Callable
from dataclasses import replace
from uuid import UUID

import pytest
from postgrest import SyncPostgrestClient

from adapters.outbound.memory_phrases import MemoryPhrases
from adapters.outbound.supabase_phrases import SupabasePhrases
from application.phrases import PhraseRepository
from domain.phrase import Phrase, Wording

TODAY = dt.date(2030, 1, 15)
BOTH = Phrase(
    "f0000000-0000-4000-8000-000000000001",
    Wording('Una "frase", 100%', "Ana Ruiz", "Obra inventada"),
    Wording("A phrase", "Ana Ruiz", "Invented work"),
    TODAY,
)
SHORT = Phrase("10000000-0000-4000-8000-000000000002", Wording("Otra frase"))


@pytest.fixture(params=["memory", pytest.param("supabase", marks=pytest.mark.database)])
def phrases(request: pytest.FixtureRequest) -> PhraseRepository:
    if request.param == "memory":
        return MemoryPhrases()
    user_id = request.getfixturevalue("new_user")()
    return SupabasePhrases(request.getfixturevalue("supabase"), user_id)


def test_there_are_no_phrases_at_first(phrases: PhraseRepository) -> None:
    assert phrases.all() == []


def test_every_value_is_kept_from_oldest_to_newest(phrases: PhraseRepository) -> None:
    phrases.add(BOTH)
    phrases.add(SHORT)

    assert phrases.all() == [BOTH, SHORT]


def test_correcting_changes_both_versions_but_not_the_day_or_the_order(
    phrases: PhraseRepository,
) -> None:
    phrases.add(BOTH)
    phrases.add(SHORT)
    original, english = Wording("Corregida", None, "Obra"), Wording("Corrected", "Ana")

    assert phrases.replace(Phrase(BOTH.id, original, english, shown_on=None))

    assert phrases.all() == [Phrase(BOTH.id, original, english, TODAY), SHORT]


def test_day_is_kept_without_changing_the_texts(phrases: PhraseRepository) -> None:
    phrases.add(BOTH)
    phrases.add(SHORT)

    assert phrases.mark_shown(SHORT.id, TODAY)

    assert phrases.all() == [BOTH, replace(SHORT, shown_on=TODAY)]


def test_deleted_phrase_is_gone_and_nothing_brings_it_back(
    phrases: PhraseRepository,
) -> None:
    phrases.add(BOTH)
    phrases.add(SHORT)

    assert phrases.delete(BOTH.id)
    assert not phrases.delete(BOTH.id)
    assert not phrases.replace(BOTH)
    assert not phrases.mark_shown(BOTH.id, TODAY)

    assert phrases.all() == [SHORT]


@pytest.mark.database
def test_deleted_phrase_leaves_no_row(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    user_id = new_user()
    phrases = SupabasePhrases(supabase, user_id)
    phrases.add(BOTH)
    phrases.delete(BOTH.id)

    rows = supabase.table("phrases").select("*").eq("user_id", str(user_id)).execute()

    assert rows.data == []


@pytest.mark.database
def test_phrases_of_another_user_are_not_read_changed_or_deleted(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    owner = SupabasePhrases(supabase, new_user())
    other = SupabasePhrases(supabase, new_user())
    owner.add(BOTH)

    assert other.all() == []
    assert not other.replace(replace(BOTH, original=Wording("Changed")))
    assert not other.mark_shown(BOTH.id, TODAY + dt.timedelta(days=1))
    assert not other.delete(BOTH.id)
    other.add(replace(BOTH, original=Wording("Same id")))

    assert owner.all() == [BOTH]
