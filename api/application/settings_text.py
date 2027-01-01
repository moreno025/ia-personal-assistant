"""What the model reads about the settings of the assistant."""

from domain.settings import AssistantSettings, Casualness, Language

CORRECTIONS_HEADING = "**Correcciones**"

LANGUAGES = {
    Language.SPANISH: "Spanish",
    Language.ENGLISH: "English",
    Language.FRENCH: "French",
    Language.ITALIAN: "Italian",
}

TONES = {
    Casualness.FORMAL: "formal. Treat the user with courtesy and distance, as "
    '"usted" in Spanish, "vous" in French or "Lei" in Italian. No slang or jokes.',
    Casualness.BUDDY: "buddy. Talk like a close friend: warm, relaxed and informal, "
    'as "tú" in Spanish. Do not swear.',
    Casualness.UNFILTERED: "unfiltered. Talk like a blunt friend who does not soften "
    "anything. You can swear about the situation, but never insult the user or "
    "laugh at them.",
}

CORRECTIONS = f"""\
- Corrections: if the last message of the user has mistakes in {{language}}, end your \
reply with this section, apart from the rest:

{CORRECTIONS_HEADING}
- "what the user wrote" → "correct form": brief explanation in Spanish.

  Always use that heading and one line for each correction, with the explanation in \
Spanish. Give 1 or 2 corrections, never more: choose the mistakes that most hinder \
understanding and do not mention that there are others. Do not write the section, or \
say that there is nothing to correct, if the message is right, only has obvious typing \
errors, or is written in Spanish. Never correct previous messages.
"""


def describe_settings(settings: AssistantSettings) -> str:
    """Write the settings, with only the rules that apply now."""
    text = describe_voice(settings) + (
        f"- Nightly review: every day at {settings.review_time:%H:%M}, or some minutes "
        "later.\n"
    )
    if settings.corrects:
        text += CORRECTIONS.format(language=LANGUAGES[settings.language])
    return text


def describe_voice(settings: AssistantSettings) -> str:
    """Write how the user wants to be talked to, without the rules to correct them."""
    language = LANGUAGES[settings.language]
    return (
        "Settings of the user:\n"
        f"- Language: {language}. Write the whole reply in {language}, even if the "
        "user writes in another language.\n"
        f"- Tone: {TONES[settings.casualness]}\n"
        f"- Practice mode: {_describe_practice(settings, language)}\n"
    )


def _describe_practice(settings: AssistantSettings, language: str) -> str:
    if not settings.practice:
        return "off. Do not correct the user."
    if not settings.practicing:
        return "on, but paused while the language is Spanish. Do not correct the user."
    if settings.level is None:
        return f"on, but the level of {language} is not known. Do not correct the user."
    return (
        f"on. The user is learning {language} with level {settings.level.value}: use "
        "only vocabulary and grammar that suit that level."
    )
