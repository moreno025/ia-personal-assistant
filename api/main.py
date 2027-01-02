"""Entry point of the API: connects the configuration and the adapters."""

import datetime as dt
import logging

from adapters.inbound.http import create_app
from adapters.outbound.anthropic_model import AnthropicModel
from adapters.outbound.supabase_client import create_supabase_client
from adapters.outbound.supabase_history import SupabaseHistory
from adapters.outbound.supabase_memories import SupabaseMemories
from adapters.outbound.supabase_phrases import SupabasePhrases
from adapters.outbound.supabase_reviews import SupabaseReviews
from adapters.outbound.supabase_sessions import SupabaseSessions
from adapters.outbound.supabase_settings import SupabaseSettings
from adapters.outbound.supabase_subscriptions import SupabaseSubscriptions
from adapters.outbound.supabase_tasks import SupabaseTasks
from adapters.outbound.web_push import WebPush
from application.access import Access
from application.chat import Chat
from application.memories import Memories
from application.nightly_review import NightlyReview
from application.notifications import Notifications
from application.phrases import Phrases
from application.reviews import ReviewReasons
from application.settings import Preferences
from application.tasks import Tasks
from application.tools import AssistantTools
from config import Settings

logging.basicConfig(level=logging.INFO)
# It logs the address of every request, with the user and the dates as filters.
logging.getLogger("httpx").setLevel(logging.WARNING)


def hide_ids(record: logging.LogRecord) -> bool:
    """Remove the identifiers from the addresses that uvicorn logs."""
    if isinstance(record.args, tuple):
        record.args = tuple(_without_id(value) for value in record.args)
    return True


def _without_id(value: object) -> object:
    if value == "/phrases/today":
        return value
    for path in ("/tasks/", "/memories/", "/phrases/"):
        if isinstance(value, str) and value.startswith(path):
            return f"{path}{{id}}"
    return value


logging.getLogger("uvicorn.access").addFilter(hide_ids)

settings = Settings()


def now() -> dt.datetime:
    """Return the current time in the time zone of the user."""
    return dt.datetime.now(settings.time_zone)


model = AnthropicModel(
    api_key=settings.anthropic_api_key.get_secret_value(),
    model=settings.chat_model,
)
supabase = create_supabase_client(
    url=settings.supabase_url,
    secret_key=settings.supabase_secret_key.get_secret_value(),
)
tasks = Tasks(SupabaseTasks(supabase, settings.user_id), now)
preferences = Preferences(SupabaseSettings(supabase, settings.user_id))
history = SupabaseHistory(supabase, settings.user_id)
reviews = SupabaseReviews(supabase, settings.user_id)
memories = Memories(SupabaseMemories(supabase, settings.user_id), now)
tools = AssistantTools(tasks, preferences, ReviewReasons(reviews, now), memories)
web_push = WebPush(
    private_key=settings.vapid_private_key.get_secret_value(),
    contact=settings.vapid_contact,
)
notifications = Notifications(
    SupabaseSubscriptions(supabase, settings.user_id), web_push, history, now
)
nightly_review = NightlyReview(
    model, tasks, preferences, reviews, history, notifications.notify_review
)
app = create_app(
    docs_enabled=settings.app_env == "development",
    chat=Chat(model, tools, preferences, history, now),
    access=Access(SupabaseSessions(settings.supabase_url), settings.user_id),
    tasks=tasks,
    preferences=preferences,
    memories=memories,
    phrases=Phrases(SupabasePhrases(supabase, settings.user_id), now),
    notifications=notifications,
    push_public_key=web_push.public_key,
)
