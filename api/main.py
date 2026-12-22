"""Entry point of the API: connects the configuration and the adapters."""

from adapters.inbound.http import create_app
from config import Settings

settings = Settings()
app = create_app(docs_enabled=settings.app_env == "development")
