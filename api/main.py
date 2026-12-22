"""Entry point of the API: connects the configuration and the adapters."""

import datetime as dt
import logging

from adapters.inbound.http import create_app
from adapters.outbound.anthropic_model import AnthropicModel
from adapters.outbound.supabase_client import create_supabase_client
from adapters.outbound.supabase_history import SupabaseHistory
from adapters.outbound.supabase_sessions import SupabaseSessions
from adapters.outbound.supabase_tasks import SupabaseTasks
from application.access import Access
from application.chat import Chat
from application.task_tools import TaskTools
from application.tasks import Tasks
from config import Settings

logging.basicConfig(level=logging.INFO)
# It logs the address of every request, with the user and the dates as filters.
logging.getLogger("httpx").setLevel(logging.WARNING)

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
tools = TaskTools(Tasks(SupabaseTasks(supabase, settings.user_id), now))
history = SupabaseHistory(supabase, settings.user_id)
app = create_app(
    docs_enabled=settings.app_env == "development",
    chat=Chat(model, tools, history, now),
    access=Access(SupabaseSessions(settings.supabase_url), settings.user_id),
)
