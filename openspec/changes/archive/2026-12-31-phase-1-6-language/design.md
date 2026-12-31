# Design

## Context

- `Chat` (`api/application/chat.py`) sends two blocks of instructions: `INSTRUCTIONS`, fixed and cached by the provider, and a current one with the dates and what waits for a confirmation. "Reply in Spanish" is in the fixed one. The model also receives the last 20 messages.
- The tools share `TaskTool` and `ToolContext`, and `TaskTools` in `task_tools.py` registers and runs all of them, although some are not about tasks.
- In the web app, `texts` is a constant that about 17 files import, and `dates.ts` and `greeting.tsx` create their formats when they are loaded. The theme is a cookie that the server reads (`lib/server/theme.ts`), so the first paint is right.
- There are 19 evals of 20, and they only compare tasks, tools, plans and questions.

See `proposal.md` for the motivation and `specs/` for the behavior. The user chose on December 31, 2026: English now, and French and Italian later; corrections at the end, apart and explained in Spanish; unfiltered with swear words but without insults; buddy at first; and a panel opened from the bar.

## Goals / Non-Goals

**Goals:**

- One set of rules for the conversation and the panel.
- Adding a language to the assistant is one more value, without a migration of the levels.
- Changing a setting does not lose the cache of the fixed instructions.

**Non-Goals:**

- Guaranteeing in code the tone or the number of corrections. They are instructions, checked with evals.
- A library of translations.

## Decisions

### 1. Two places, according to who uses each preference

| Preference | Place | Reason |
| --- | --- | --- |
| Theme and language of the interface | Cookies of the browser | The login needs them before there is a session |
| Language, practice, levels and casualness | Table `settings` | The API needs them in every message, from any device |

The language of the interface has to be chosen once per browser. Storing it also in the table would need a synchronization between both, without a real advantage for one user.

### 2. The table

```sql
settings (
  user_id     uuid primary key,   -- one row per user
  created_at  timestamptz,
  language    text  check (es, en, fr, it),
  practice    boolean,
  levels      jsonb check (object),   -- {"en": "B1"}
  casualness  text  check (formal, buddy, unfiltered)
)
```

`levels` is JSON because it is always read and saved with the rest: one read for each message, and one write that changes the language and its level together. Pydantic validates its content in the adapter. Alternatives: a table `practice_levels` validates more but adds policies and grants for three values; one column per language needs a migration for each new one. A table will make sense if more is stored for each language, such as frequent mistakes.

There is no row until the first change: the adapter returns nothing and the use case applies the default values, so neither the seed nor the hosted database need preparation. Saving is an upsert of the whole row, by its primary key. `service_role` gets `select`, `insert` and `update`, not `delete`.

### 3. Rules and use case

- `domain/settings.py`: the enumerations, the immutable `AssistantSettings` with its default values, the function that applies a partial change and `corrects`, which tells whether there are corrections: practice on, a language other than Spanish and a level for it.
- `application/settings.py`: the port `SettingsRepository` (`get` and `save`) and the use case `Preferences` (`current` and `change`), shared by the chat, the tool and the endpoints. The name avoids a mix-up with `Settings` of `config.py`.

The level of a change belongs to the language that results from it, so "French, A1" is one change. Practice without a level is valid: rejecting it would force the assistant to keep half a request in its memory. There are just no corrections.

Two changes at the same instant from the panel and the chat can overwrite each other. The last one wins, as with the tasks.

### 4. Settings in the current block

`Chat.reply` reads the settings with the history and writes them in the current block, next to the dates. In the fixed block, each change would write the cache again, and one version for each combination would hardly be reused.

`application/settings_text.py` describes the settings for the model. It only includes the text that applies: the language, one of the three tones and, if there are corrections, their rules and the level. The same function writes the result of `change_settings`, because the current block of that message has the old values. The result says that it replaces them, so the same reply already follows the change.

The fixed block loses "Reply in Spanish" and gains what is always true:

- The current settings prevail over the language and tone of the previous messages.
- What is a lasting change and what is a request for one reply.
- The language of the interface and the theme are in the settings panel of the app.
- The title of a task keeps the language of the user, with its mistakes corrected.
- The casualness never changes the honesty, the brevity or the confirmations, and a delicate matter softens it.

### 5. Corrections are text with a fixed shape

```text
Done! "Buy milk" is saved for tomorrow, Friday 1 January.

**Correcciones**
- "I go" → "I went": con "yesterday" se usa el pasado.
- "remind me buy" → "remind me to buy": "remind" lleva "to" antes del verbo.
```

The heading is always the same, so that an eval can count the lines after it, and the chat already shows lists and bold. Alternative: a tool and a card, as with the plan. The code could then enforce the limit, but it needs one more request to the model per message, a column and a component. It is the next step if the user wants to review their mistakes.

The messages of the buttons are ordinary text and can be in another language than the reply. The rules say that a confirmation is never corrected and never changes the language, instead of adding a mark to `POST /chat`.

### 6. Tools that are not about tasks

`change_settings` has four fields, `language`, `practice`, `level` and `casualness`, where null keeps the value. It goes in `application/settings_tools.py`, and it is marked as changing data, so a later failure says that something may be saved.

As the skill `new-tool` foresees, this is the moment to generalize: `TaskTool` becomes `Tool`, and the registry, the session and `TaskTools`, now `AssistantTools`, move from `task_tools.py` to `application/tools.py`. The skill is updated with the new names and the new limit of evals.

### 7. Endpoints

`adapters/inbound/http_settings.py` returns a router with `GET /settings` and `PATCH /settings`, in the private group, so the test of endpoints without a session covers them. `PATCH` forbids unknown fields and tells "not sent" from a value. Null is not valid. Every response has `language`, `practice`, `levels` and `casualness`.

In the web app, `app/api/settings/route.ts` uses `forwardToApi` and `forwardChange` as they are. The page does not need a code for a 422: its controls only offer valid values.

### 8. Texts in two languages

- `lib/language.ts` has the languages and the cookie, and `lib/server/language.ts` reads it, like the theme. Any other value is Spanish.
- `lib/texts/en.ts` has the type `Texts`, so a missing text does not compile. `es` stops being the inferred literal language: `language` and `locale` are typed for both.
- `lib/texts/index.ts` offers `textsFor(language)`. Server components call it with the cookie. Client components use `useTexts()`, from a context in `components/texts.tsx` that the layout fills.
- The provider receives the language and not the texts: some of them are functions, and React cannot send functions from the server to the browser. Both files reach the browser, which is a few kilobytes.
- `dates.ts` receives the texts as an argument and keeps the formats of each locale. English uses `en-GB`, with the day before the month and 24 hours, as in the rest of the app.
- The title of the page moves to `generateMetadata`.

Changing the language writes the cookie and calls `router.refresh()`, which draws the server part again and keeps the state of the client part: the conversation, a reply in progress and the draft. The language has only one source, the cookie. Alternatives: `next-intl` or similar solves plurals, routes and many languages that this app does not have; an address per language, such as `/en`, is for public pages.

### 9. The panel

`components/settings.tsx` is a `<dialog>`, like the form of a task, which already manages the focus and Escape. `Home` replaces the theme buttons and both buttons to sign out with one button, visible at any width.

- App: the theme buttons that already exist, now with their names, and the language.
- Assistant: `lib/settings/` has the types, the client and a reducer (loading, ready, failed, expired), as in `lib/agenda/`. It loads each time that the panel opens. While a change is being saved, the controls are disabled; then the response replaces the values, or the previous ones stay with a notice.

### 10. Evals

`Case` gets the settings before the phrase and the expected ones, which by default are the same: so every existing case also checks that nothing changes them. It also gets the language of the reply and the range of corrections. The language is recognized by counting very common words of each one; it is enough to tell Spanish from English and has no cost.

Seven new cases, 26 in total: starting to practice with a level, a translation that changes nothing, the language of the app, a message with mistakes, a correct one, a button in Spanish while practicing English, and a change of tone. The tone itself is reviewed by the user, because no reliable check in code exists.

Results on December 31, 2026: the seven new cases passed 3 of 3 times each. In the run of all of them, 25 of 26 passed. The other one, the change of tone, had a right reply in Spanish that the check took for French: its list of common words was corrected, all the replies received were checked again without the model, and the case passed when repeated. The complete run used 309,700 input tokens (292,225 read from the cache and 17,307 written to it) and 5,711 output tokens, about 0.16 USD with the prices of December 2026.

## Risks / Trade-offs

- [The previous messages pull the model towards the old language or tone] → The rule in the fixed block, and the button case, which has a previous message in Spanish.
- [The model gives more than two corrections or invents a mistake] → Two cases of the evals, repeated several times. If it is not reliable, the card of decision 5.
- [The new tone makes the replies longer or worsens the use of the tools] → All the evals run again, not only the new ones.
- [Unfiltered goes too far] → It is never the default, the limits are explicit and the user reviews it with the real model.
- [One more read before each reply] → It is one row by its primary key. If it fails, the message ends as unavailable, like the history.
- [The settings of the assistant are not on screen before the panel loads] → Only that group waits. The one of the app is always ready.
- [Passing the texts touches almost every component] → It is done before the English file and the panel, without changing behavior, so the existing tests protect it.

## Migration Plan

1. The user applies the migration to the local database and it is tested there.
2. The user applies it to the hosted database before using the new API with it. The table is new, so the previous version keeps working.
3. To go back, the previous version of the code is enough: it ignores the table.
