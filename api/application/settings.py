"""Use case of the settings of the assistant and the port that stores them."""

from typing import Protocol

from domain.settings import AssistantSettings, SettingsChange


class SettingsRepository(Protocol):
    """Port: any place that can store the settings."""

    def get(self) -> AssistantSettings | None:
        """Return the settings, or None if they have never been saved."""
        ...

    def save(self, settings: AssistantSettings) -> None:
        """Replace all the settings."""
        ...


class Preferences:
    """Read and change the settings, from the conversation or from the web app."""

    def __init__(self, repository: SettingsRepository) -> None:
        self._repository = repository

    def current(self) -> AssistantSettings:
        """Return the settings, with the default values before the first change."""
        return self._repository.get() or AssistantSettings()

    def change(self, change: SettingsChange) -> AssistantSettings:
        """Save a partial change and return all the settings."""
        settings = self.current().changed(change)
        self._repository.save(settings)
        return settings
