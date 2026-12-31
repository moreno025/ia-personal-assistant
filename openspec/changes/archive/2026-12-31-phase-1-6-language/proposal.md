# Proposal

## Why

The assistant always replies in Spanish and with the same tone unless it is asked again, and the interface exists only in Spanish. Phase 1.6 makes these preferences lasting, so that the user can practice a language with corrections and choose how the assistant talks to them.

## What Changes

- The assistant has settings that are kept: the language of its replies (Spanish, English, French or Italian), the practice mode, a level from A1 to C2 for each language, and the casualness (formal, buddy or unfiltered). They start as Spanish, without practice and buddy.
- They change by asking the assistant, with the new tool `change_settings`, or in the web app. A request for only one reply, such as "dime esto en inglés", changes nothing.
- With the practice mode on, a reply in a language other than Spanish ends with 1 or 2 corrections of the message of the user, apart from the rest and explained in Spanish. Without mistakes there is no such section.
- The casualness changes only the words. Unfiltered is blunt and can swear about the situation, never insult the user.
- New endpoints in the API: `GET /settings` and `PATCH /settings`.
- The interface can be used in Spanish or English. It is chosen in each browser, like the theme, and does not depend on the language of the assistant.
- New settings panel, opened from the bar. It gathers the theme, the language of the interface, the settings of the assistant and the button to sign out, which leave the bar and the chat.
- The evals can be up to 26 instead of 20, and can also check the settings, the language of the reply and the number of corrections.

Out of scope:

- The interface in French or Italian, and detecting the language of the browser.
- Changing the language of the interface or the theme from the conversation: the assistant says where to do it.
- Corrections as separate data, a history of mistakes, exercises, and estimating or raising the level automatically.
- The time of the nightly review (1.8). The time zone stays in the configuration of the API.
- Translating tasks or messages that already exist.
- The name and personality of the character (3.3).

## Capabilities

### New Capabilities

- `assistant-settings`: the lasting preferences of the assistant, how they change and how they affect its replies.
- `web-settings`: the panel where the user sees and changes the preferences of the app and of the assistant.

### Modified Capabilities

- `assistant-tools`: the assistant can change its settings.
- `chat`: replies follow the settings, and a failure also tells whether a setting was changed.
- `assistant-evals`: up to 26 evals, not only in Spanish, which can also check settings, language and corrections.
- `web-appearance`: interface in Spanish or English, and the theme is chosen in the settings panel.
- `web-agenda`: the reasons of the form are in the language of the interface.
- `web-session`: signing out is in the settings panel.

## Impact

- API: new domain rules, use case, port with two adapters, tool and endpoints; the chat, the registry of tools and the evals.
- Web app: every component that shows text, the dates, the home, a new panel and its route to the API.
- Database: one migration that adds the table `settings`. It does not change existing data.
- No new dependencies, environment variables or paid services. Each message makes one more read of the database and sends some more text to the model. Corrections make the replies longer.
- Documentation: `README.md`, `CLAUDE.md`, `openspec/config.yaml`, `docs/requirements.md`, `docs/decisions.md`, `docs/structure.md` and the skill `new-tool`.
