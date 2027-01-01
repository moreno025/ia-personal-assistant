"""Test that every place that stores the reviews behaves in the same way."""

import datetime as dt
from collections.abc import Callable
from dataclasses import replace
from uuid import UUID

import pytest
from postgrest import SyncPostgrestClient

from adapters.outbound.memory_reviews import MemoryReviews
from adapters.outbound.supabase_reviews import SupabaseReviews
from application.reviews import ReviewRepository
from domain.review import Review, ReviewedTask

MONDAY = dt.date(2030, 1, 14)
TUESDAY = dt.date(2030, 1, 15)
REVIEW = Review(
    MONDAY,
    done=(ReviewedTask("1", 'Ñu, "comillas" y 100 %', MONDAY),),
    pending=(ReviewedTask("2", "Banco", MONDAY), ReviewedTask("3", "Gym", MONDAY)),
    overdue=(ReviewedTask("4", "Informe", dt.date(2029, 12, 31)),),
)


@pytest.fixture(params=["memory", pytest.param("supabase", marks=pytest.mark.database)])
def reviews(request: pytest.FixtureRequest) -> ReviewRepository:
    if request.param == "memory":
        return MemoryReviews()
    user_id = request.getfixturevalue("new_user")()
    return SupabaseReviews(request.getfixturevalue("supabase"), user_id)


def test_there_are_no_reviews_at_first(reviews: ReviewRepository) -> None:
    assert reviews.get(MONDAY) is None
    assert reviews.last() is None


@pytest.mark.parametrize("review", [REVIEW, Review(MONDAY)])
def test_every_value_is_kept(reviews: ReviewRepository, review: Review) -> None:
    assert reviews.save(review) == review
    assert reviews.get(MONDAY) == review


def test_second_save_of_a_day_returns_the_first_review(
    reviews: ReviewRepository,
) -> None:
    reviews.save(REVIEW)

    assert reviews.save(Review(MONDAY)) == REVIEW
    assert reviews.get(MONDAY) == REVIEW


def test_last_review_is_the_one_of_the_latest_day(reviews: ReviewRepository) -> None:
    reviews.save(Review(TUESDAY))
    reviews.save(REVIEW)

    assert reviews.last() == Review(TUESDAY)


def test_only_the_reasons_of_that_day_change(reviews: ReviewRepository) -> None:
    reviews.save(REVIEW)
    reviews.save(Review(TUESDAY))

    reviews.set_reasons(MONDAY, "Estaba malo")

    assert reviews.get(MONDAY) == replace(REVIEW, reasons="Estaba malo")
    assert reviews.get(TUESDAY) == Review(TUESDAY)


@pytest.mark.database
def test_reviews_of_another_user_are_not_read_or_changed(
    supabase: SyncPostgrestClient, new_user: Callable[[], UUID]
) -> None:
    owner = SupabaseReviews(supabase, new_user())
    other = SupabaseReviews(supabase, new_user())
    owner.save(REVIEW)

    assert other.get(MONDAY) is None
    assert other.last() is None
    other.set_reasons(MONDAY, "Changed")
    assert other.save(Review(MONDAY)) == Review(MONDAY)
    assert owner.get(MONDAY) == REVIEW
