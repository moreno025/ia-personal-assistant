"""Outbound adapter: reviews kept in memory, for tests and evals."""

import datetime as dt
from dataclasses import replace

from domain.review import Review


class MemoryReviews:
    """Implement the ReviewRepository port with a dictionary."""

    def __init__(self) -> None:
        self._reviews: dict[dt.date, Review] = {}

    def get(self, day: dt.date) -> Review | None:
        """Return the review of a day, or None if there is none."""
        return self._reviews.get(day)

    def last(self) -> Review | None:
        """Return the review of the most recent day, or None if there is none."""
        return self._reviews[max(self._reviews)] if self._reviews else None

    def save(self, review: Review) -> Review:
        """Store the review, unless its day already has one, and return the stored."""
        return self._reviews.setdefault(review.date, review)

    def set_reasons(self, day: dt.date, reasons: str) -> None:
        """Replace the reasons of a review, and nothing else."""
        if day in self._reviews:
            self._reviews[day] = replace(self._reviews[day], reasons=reasons)
