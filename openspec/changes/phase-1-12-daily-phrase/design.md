# Design

## Context

- The memories (1.11) already have the same shape: a small list with limits, a panel tab, `forwardToApi` and `forwardItemChange` in the web server, and a 422 with a code that the page translates.
- `Tabs` in `web/components/settings.tsx` assumes two tabs: any arrow goes to the other one.
- `main.py` has `now()`, in the time zone of the user. The agenda already gets "today" from it, and not from the device.
- On the desktop, the day card starts at a fixed 124 px, just below the date. On the phone, the greeting is over the landscape, which starts at 74 px.

See `proposal.md` for the motivation and `specs/` for the behavior. The user decided on January 2, 2027: no use of AI, phrases added in a panel, an optional author and work, a random draw among the half that has gone longest without being shown, and an English version only for the list that they already have.

## Goals / Non-Goals

**Goals:**

- The draw is a rule of the domain, tested without a database or a clock.
- Nothing of this phase adds tokens to the conversation.

**Non-Goals:**

- Sharing code with the memories by making both generic. They look alike today, but they change for different reasons. Only what is already shared is reused.

## Decisions

### 1. The table

```sql
phrases (
  id          uuid,
  user_id     uuid,
  created_at  timestamptz,
  text        text,
  author      text null,
  work        text null,
  text_en     text null,
  author_en   text null,
  work_en     text null,
  shown_on    date null,
  primary key (user_id, id),
  check (text_en is not null or (author_en is null and work_en is null))
)
```

`service_role` gets `select`, `insert`, `delete`, and `update` of only the texts and `shown_on`. The limits live in `domain/`. With 500 rows at most, the primary key is enough as an index, and the list fits in one response of Supabase, which returns 1000 rows at most.

Alternative for the versions: a table with one row per language. It would allow more languages, but the interface has two and only the loaded list has both. The original text has no language: the app does not ask for it, because it does not need it to apply the rule.

### 2. Rules and use case

- `domain/phrase.py`: `Wording` (text, author and work, with their limits), the immutable `Phrase` with its original wording, its optional English one and `shown_on`, the limit of 500 and `draw`.
- `application/phrases.py`: the port `PhraseRepository` and the use case `Phrases` (`all`, `add`, `correct`, `delete`, `of_today`).

The port has `add`, `replace`, `delete` and `mark_shown` apart. `replace` only writes the texts, so a correction cannot overwrite the day written by another device. `replace` and `mark_shown` tell whether the row exists: a deleted phrase must not come back.

### 3. The draw

```text
of_today(today):
  a phrase with shown_on = today  -> that one
  no phrases                      -> none
  phrases never shown             -> draw among them
  otherwise                       -> order by shown_on, draw in the first half
  save shown_on = today
```

- The half is rounded up, so there is always a candidate. With `n` phrases, one that was just shown waits until `n // 2` others have been shown.
- Those never shown go first because, with 200 phrases, a new one would have 1% each day and could take months to appear. In exchange, adding many at once makes the old ones wait.
- The random generator is `random.Random(today.toordinal())`, and the candidates have a fixed order: `shown_on`, `created_at` and `id`. Two devices that ask at once draw the same, without locks or functions in the database, and the tests are repeatable.
- If `mark_shown` does not find the row, another device deleted it: the phrases are read and drawn again.

Alternatives: the number of the day modulo the number of phrases stores nothing, but adding or deleting one would change the phrase in the middle of the day. Pure chance repeats soon: with 30 phrases, more likely than not within a week.

### 4. `GET /phrases/today` writes

The first request of the day saves the choice. A `GET` should not change anything that the client notices, and it does not: repeating it gives the same answer. Choosing it in the nightly schedule would avoid the write, but a failure there would leave the day without a phrase, and it would need the same code for the first phrase and for a deleted one.

It responds `{"phrase": null}` without phrases, because it is not an error.

### 5. Endpoints

`adapters/inbound/http_phrases.py` follows `http_memories.py`, in the private group. The body of a phrase is `text`, `author`, `work` and `english`, which is null or has the same three fields. `POST` does not accept `english`. `PATCH` forbids unknown fields, and what is not sent stays the same. The codes of the 422 are `blank`, `too_long`, `repeated`, `full` and `no_english`.

The API sends both versions and the web app chooses: the language of the interface belongs to the browser, and changing it must not need another request. The filter of `main.py` that hides identifiers in the access log also covers `/phrases/`.

### 6. Main screen

- `components/phrase.tsx` shows a `figure` with the text in a `q`, whose quotation marks the browser writes, and a `figcaption` with the author and the work. The English version declares `lang="en"`, and the original of a phrase with two versions `lang="es"`. A phrase with one version declares none, because its language is not known.
- `useAgenda` is not reused: the phrase is one request without changes. It is loaded on opening, on `visibilitychange` and when the panel closes. An answer that fails keeps the phrase that was on screen.
- On the desktop, the greeting, the phrase, the notice and the day become one column over the landscape, instead of fixed distances. The day takes the height that is left and scrolls inside, as now.
- On the phone, the phrase goes under the greeting, over the landscape, with the color of the cards behind it so that the contrast does not depend on the drawing. It is hidden by the same rule that hides the landscape with the keyboard open.

### 7. Panel

- `TABS` gets `phrases`, and the arrows move to the next or the previous tab and go around.
- `lib/phrases/` has the types, the client, the reducer and the function that chooses the version, and `components/phrases.tsx` the list and the form.
- `DeleteConfirmation` is used as it is.

### 8. First load

A single SQL file, outside the repository, inserts the list with its English versions. It is personal data, and the repository is public. Before giving it to the user, it is checked against the rules of the domain, because SQL skips them, and it does not insert a text that already exists, so running it twice is harmless. The user reviews the English versions first and runs it in the hosted database after the migration.

Alternative: a field to paste many at once. It would need to read a format and explain which lines failed, for a single use.

## Risks / Trade-offs

- [An English version is not the real quote] → The user reviews them before loading them, and they can be corrected in the panel.
- [The longest phrase takes too much of the phone] → It is checked with every field at its maximum at 390 pixels. If it does not fit, the limit of the text is lowered with the permission of the user before closing the phase.
- [The new column of the desktop moves the notice or the chat] → The screens of the previous phases are checked again in the browser.
- [A phrase added while two devices draw at once could give them different ones] → It needs the same second and one user. The next request shows one of the two in both, because the order is fixed.
- [A list of 500 is long in a panel] → It scrolls, with the newest first. Searching is added if it is missed.

## Migration Plan

1. The user applies the migration to the local database and it is tested there.
2. The user applies it to the hosted database before merging. The published version ignores the new table.
3. After publishing, the user runs the SQL of the first load.
4. To go back, the previous version of the code is enough.
