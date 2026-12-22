"""Entry point of the API: connects the configuration and the adapters."""

import datetime as dt
import logging

from adapters.inbound.http import create_app
from adapters.outbound.anthropic_model import AnthropicModel
from adapters.outbound.memory_tasks import MemoryTasks
from application.chat import Chat
from application.task_tools import TaskTools
from application.tasks import Tasks
from config import Settings

logging.basicConfig(level=logging.INFO)

settings = Settings()


def now() -> dt.datetime:
    """Return the current time in the time zone of the user."""
    return dt.datetime.now(settings.time_zone)


model = AnthropicModel(
    api_key=settings.anthropic_api_key.get_secret_value(),
    model=settings.chat_model,
)
tools = TaskTools(Tasks(MemoryTasks(), now))
app = create_app(
    docs_enabled=settings.app_env == "development", chat=Chat(model, tools, now)
)
