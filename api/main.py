"""Entry point of the API: connects the configuration and the adapters."""

import logging

from adapters.inbound.http import create_app
from adapters.outbound.anthropic_model import AnthropicModel
from application.chat import Chat
from config import Settings

logging.basicConfig(level=logging.INFO)

settings = Settings()
model = AnthropicModel(
    api_key=settings.anthropic_api_key.get_secret_value(),
    model=settings.chat_model,
)
app = create_app(docs_enabled=settings.app_env == "development", chat=Chat(model))
