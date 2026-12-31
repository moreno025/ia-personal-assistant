"""Outbound adapter: settings kept in memory, for tests and evals."""

from domain.settings import AssistantSettings


class MemorySettings:
    """Implement the SettingsRepository port with a variable."""

    def __init__(self, settings: AssistantSettings | None = None) -> None:
        self._settings = settings

    def get(self) -> AssistantSettings | None:
        """Return the settings, or None if they have never been saved."""
        return self._settings

    def save(self, settings: AssistantSettings) -> None:
        """Replace all the settings."""
        self._settings = settings
