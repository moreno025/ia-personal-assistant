"""Use case: save the review of the day and ask about what was not done."""

import datetime as dt
import logging
from collections.abc import Callable

from application.chat import REMEMBERED_MESSAGES
from application.conversation import (
    NIGHTLY_REVIEW,
    describe_day,
    remember,
    write_dated,
)
from application.history import MessageHistory, StoredMessage
from application.model import ChatModel, Instructions
from application.reviews import ReviewRepository
from application.settings import Preferences
from application.settings_text import describe_voice
from application.tasks import Tasks
from application.tool_base import to_json
from domain.review import Review, is_due, review_day
from domain.settings import AssistantSettings

logger = logging.getLogger(__name__)

MAX_NAMED_TASKS = 10

INSTRUCTIONS = """\
You are the personal assistant of a single user. The day ends and you write first: \
this is the message of the nightly review, which the user will read later. You cannot \
change any task now.

- Follow the settings of the user. They prevail over the language and the tone of the \
previous messages.
- The review is the only source of what was done and what was not. The previous \
messages are of today and only tell you how the day went.
- Be brief: a few sentences, or a short list if there are several tasks. Keep the \
titles of the tasks as they are written, without translating them.
- Acknowledge what was done, without exaggerating.
- If there are tasks that were not done, name every one that you receive, also the \
overdue ones, and ask what to do with them: move them to another day, skip them or \
delete them. If there are more, say how many. Then invite the user, once and without \
insisting, to tell why they were not done. Never blame the user.
- If everything was done, do not ask what to do with any task.
- Never say that you have moved, skipped or deleted something, and do not correct the \
mistakes of the user.
- In delicate matters, such as health or a hard moment, be considerate and do not \
swear or joke, whatever the tone is.
"""


class UnfinishedMessageError(Exception):
    """The model did not finish the message of the review."""


class NightlyReview:
    """Do what is missing of the review of today. It can run any number of times."""

    def __init__(
        self,
        model: ChatModel,
        tasks: Tasks,
        preferences: Preferences,
        reviews: ReviewRepository,
        history: MessageHistory,
        notify: Callable[[dt.date], None],
    ) -> None:
        """Receive what it reads and writes, and how to tell that a day is ready."""
        self._model = model
        self._tasks = tasks
        self._preferences = preferences
        self._reviews = reviews
        self._history = history
        self._notify = notify

    def run(self, now: dt.datetime) -> None:
        """Save the review and its message, and notify it, if it is time.

        `now` is in the time zone of the user. A failure is raised, and the next run
        does what this one could not.
        """
        settings = self._preferences.current()
        if not is_due(now, settings.review_time):
            logger.info("Nightly review: not yet")
            return
        today = now.date()
        review = self._reviews.get(today)
        if review is None:
            review = self._reviews.save(self._photograph(today))
            logger.info("Nightly review: saved")
        if review.is_empty:
            logger.info("Nightly review: nothing to ask")
            return
        if self._history.has_review(today):
            logger.info("Nightly review: already done")
        else:
            self._history.add_review(self._write(review, settings, now))
            logger.info("Nightly review: message stored")
        self._notify(today)

    def _photograph(self, day: dt.date) -> Review:
        return review_day(
            day,
            completed=self._tasks.completed_on(day),
            agenda=self._tasks.agenda(day, day),
            overdue=self._tasks.overdue_on(day),
        )

    def _write(
        self, review: Review, settings: AssistantSettings, now: dt.datetime
    ) -> StoredMessage:
        zone = now.tzinfo
        of_today = [
            message
            for message in self._history.recent(REMEMBERED_MESSAGES)
            if message.created_at.astimezone(zone).date() == review.date
        ]
        reply = self._model.generate(
            Instructions(INSTRUCTIONS, describe_voice(settings) + _describe(review)),
            [],
            [*remember(of_today, zone), write_dated(NIGHTLY_REVIEW, now, zone)],
            lambda text: None,
        )
        logger.info(
            "Nightly review: outcome=%s input_tokens=%d output_tokens=%d",
            reply.outcome,
            reply.input_tokens,
            reply.output_tokens,
        )
        if reply.outcome != "finished" or not reply.text.strip():
            raise UnfinishedMessageError
        return StoredMessage(
            "assistant",
            reply.text,
            now,
            reply.input_tokens,
            reply.output_tokens,
            review_date=review.date,
        )


def _describe(review: Review) -> str:
    named = review.undone[:MAX_NAMED_TASKS]
    content = {
        "done": {
            "total": len(review.done),
            "titles": [task.title for task in review.done[:MAX_NAMED_TASKS]],
        },
        "not_done_today": [task.title for task in named if task in review.pending],
        "overdue": [
            {"title": task.title, "last_day": describe_day(task.last_day)}
            for task in named
            if task in review.overdue
        ],
        "more_not_done": len(review.undone) - len(named),
    }
    return f"Review of {describe_day(review.date)}: {to_json(content)}\n"
