"""Entry point of the scheduled work, which Vercel starts without an address."""

import datetime as dt
import logging

from pydantic import ValidationError
from vercel.schedules import schedule

from adapters.outbound.supabase_client import create_supabase_client
from adapters.outbound.supabase_settings import SupabaseSettings
from application.settings import Preferences
from config import Settings

logging.basicConfig(level=logging.INFO)
# It logs the address of every request, with the user as a filter.
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


class ScheduledWorkError(Exception):
    """A run failed. Its message is shown by Vercel: nothing private in it."""


@schedule(
    cron="*/15 18-23 * * *",
    timezone="Europe/Madrid",
    regions=["dub1"],
    max_duration=dt.timedelta(minutes=1),
)
def review() -> None:
    """Check that a scheduled run has the configuration and the database."""
    # Not when importing: Vercel imports this file to build the app.
    try:
        settings = Settings()
    except ValidationError as error:
        names = sorted({str(detail["loc"][0]) for detail in error.errors()})
        raise ScheduledWorkError(f"Configuration: {', '.join(names)}") from None
    logger.info("Scheduled run: the configuration works")

    try:
        supabase = create_supabase_client(
            url=settings.supabase_url,
            secret_key=settings.supabase_secret_key.get_secret_value(),
        )
        Preferences(SupabaseSettings(supabase, settings.user_id)).current()
    except Exception as error:
        raise ScheduledWorkError(f"Database: {type(error).__name__}") from None
    logger.info("Scheduled run: the database works")
