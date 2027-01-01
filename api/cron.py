"""Entry point of the scheduled work, which Vercel starts without an address.

In development nothing starts it on its own. To review today as if it were that time:
    python cron.py 22:30
"""

import argparse
import datetime as dt

from pydantic import ValidationError
from vercel.schedules import schedule


class ScheduledWorkError(Exception):
    """A run failed. Its message is shown by Vercel: nothing private in it."""


@schedule(
    cron="*/15 18-23 * * *",
    timezone="Europe/Madrid",
    regions=["dub1"],
    max_duration=dt.timedelta(minutes=3),
)
def review() -> None:
    """Do what is missing of the review of today."""
    run_review()


def run_review(time: dt.time | None = None) -> None:
    """Run the nightly review now or, only in development, at a time of today."""
    # Not when importing: Vercel imports this file to build the app.
    try:
        from main import nightly_review, now, settings
    except ValidationError as error:
        names = sorted({str(detail["loc"][0]) for detail in error.errors()})
        raise ScheduledWorkError(f"Configuration: {', '.join(names)}") from None
    moment = now()
    if time is not None:
        if settings.app_env != "development":
            raise ScheduledWorkError("The time can only be chosen in development")
        moment = dt.datetime.combine(moment, time, moment.tzinfo)
    try:
        nightly_review.run(moment)
    except Exception as error:
        raise ScheduledWorkError(f"Review: {type(error).__name__}") from None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Review today at a chosen time.")
    parser.add_argument("time", type=dt.time.fromisoformat, help="such as 22:30")
    run_review(parser.parse_args().time)
