"""Tool that lets the model change the settings of the assistant."""

from typing import Any

from pydantic import Field

from application.settings_text import LANGUAGES, describe_settings
from application.tool_base import HourAndMinute, Tool, ToolContext
from domain.settings import Casualness, Language, Level, SettingsChange


class ChangeSettings(Tool):
    """Change from now on how you talk to the user, or the time of the nightly review.

    Use it only when the user asks for a lasting change, such as "from now on", "talk
    to me in English", "I want to practice French" or "be more formal". A translation,
    a request for only one reply or a message written in another language changes
    nothing. It does not change the language or the theme of the app.
    """

    name = "change_settings"
    changes_data = True

    language: Language | None = Field(
        description="Language of your replies: es, en, fr or it. Null to keep it"
    )
    practice: bool | None = Field(
        description="True if the user wants to practice or learn the language, false "
        "to stop the corrections. Null to keep it, also when going back to Spanish"
    )
    level: Level | None = Field(
        description="Level of the user in the resulting language, which cannot be "
        "Spanish. Null if the user did not say it: do not guess it"
    )
    casualness: Casualness | None = Field(
        description="formal, buddy (relaxed) or unfiltered (blunt, can swear). Null "
        "to keep it"
    )
    review_time: HourAndMinute | None = Field(
        description="Time of the nightly review as HH:MM, 24 hours: any quarter of an "
        "hour from 18:00 to 23:00. If the user asks for another time, do not choose "
        "one for them: say which ones are possible. Null to keep it"
    )

    def run(self, context: ToolContext) -> dict[str, Any]:
        change = SettingsChange()
        if self.language is not None:
            change["language"] = self.language
        if self.practice is not None:
            change["practice"] = self.practice
        if self.level is not None:
            change["level"] = self.level
        if self.casualness is not None:
            change["casualness"] = self.casualness
        if self.review_time is not None:
            change["review_time"] = self.review_time
        settings = context.preferences.change(change)
        result = {
            "saved": True,
            "current_settings": "They replace the previous ones, also in this reply. "
            + describe_settings(settings),
        }
        if settings.practicing and settings.level is None:
            result["next"] = (
                f"Ask the user their level of {LANGUAGES[settings.language]}, from A1 "
                "to C2: without it there are no corrections"
            )
        return result
