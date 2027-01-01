"""Port that stores the reviews, and the use case that completes the last one."""

import datetime as dt
from collections.abc import Callable
from typing import Protocol

from domain.review import InvalidReasonError, Review


class ReviewRepository(Protocol):
    """Port: any place that can store the reviews."""

    def get(self, day: dt.date) -> Review | None:
        """Return the review of a day, or None if there is none."""
        ...

    def last(self) -> Review | None:
        """Return the review of the most recent day, or None if there is none."""
        ...

    def save(self, review: Review) -> Review:
        """Store the review, unless its day already has one, and return the stored."""
        ...

    def set_reasons(self, day: dt.date, reasons: str) -> None:
        """Replace the reasons of a review, and nothing else."""
        ...


class ReviewReasons:
    """Keep why something was not done, when the user tells it."""

    def __init__(
        self, repository: ReviewRepository, now: Callable[[], dt.datetime]
    ) -> None:
        """Receive the storage and a clock in the time zone of the user."""
        self._repository = repository
        self._now = now

    def add(self, reason: str) -> Review:
        """Add a reason to the last review, or raise InvalidReasonError."""
        last = self._repository.last()
        if last is None:
            raise InvalidReasonError("There is no nightly review yet")
        review = last.with_reason(reason, self._now().date())
        self._repository.set_reasons(review.date, review.reasons or "")
        return review
