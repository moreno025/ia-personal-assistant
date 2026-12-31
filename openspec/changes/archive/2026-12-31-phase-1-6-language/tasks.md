# Tasks

The user runs every command that changes a database or signs in to the hosted project.

## 1. Rules of the settings

- [x] 1.1 Update `docs/requirements.md` (languages, levels, `settings`, limit of evals and what is left for 1.8) and record the decisions of the user in `docs/decisions.md`; verify that they match `proposal.md`
- [x] 1.2 Create `domain/settings.py` with the values, the partial change and when there are corrections; verify with tests the level of each language, the level for Spanish, and each condition of the corrections on its own
- [x] 1.3 Create the port and the use case in `application/settings.py` and the memory adapter; verify with tests the default values, a partial change and that a rejected one saves nothing

## 2. Storage

- [x] 2.1 Write the migration of the table `settings` with the skill `supabase-migration`; the user applies it to the local database, and the tests of access and of each check pass
- [x] 2.2 Create the Supabase adapter; verify that the shared tests pass for both adapters, and that the settings of another user are not read or changed

## 3. Settings in the conversation

- [x] 3.1 Move the registry and the session of the tools to `application/tools.py` with their new names, without changing behavior; verify that the existing tests pass, and update the skill `new-tool`
- [x] 3.2 Write the text that describes the settings to the model; verify with tests that it only has the chosen tone, and the rules of the corrections only when they apply
- [x] 3.3 Read the settings in each message and put them in the current block, with the new rules in the fixed one; verify with tests that the fixed block is the same with any settings, and that without settings the model is not called
- [x] 3.4 Add the tool `change_settings` with the skill `new-tool`; verify its result, each error, `changes_saved` after a failure, and that the log has no values
- [x] 3.5 Add `GET /settings` and `PATCH /settings`; verify their scenarios, the 422 and the 503, and that the test of endpoints without a session includes them
- [x] 3.6 Extend the evals with the settings, the language, the corrections and the seven new cases; verify the checks with invented replies, without the real model
- [x] 3.7 Run the evals after telling the user the cost, first the new cases several times and then all of them; verify that all pass and record the tokens in `design.md`

## 4. Interface in two languages

- [x] 4.1 Create the cookie of the language and its reading in the server; verify with tests a valid value, an unknown one and none
- [x] 4.2 Replace the constant `texts` with `textsFor` and the context, in components, dates and greeting, only with Spanish; verify that the existing tests pass and that nothing imports the constant
- [x] 4.3 Write `lib/texts/en.ts`; verify that it compiles, and with tests the login, a day, a week between two months, a plan and an error of the form in English
- [x] 4.4 Declare the language and the title of the page from the cookie; verify with a test that the server already draws the page in English

## 5. Settings panel

- [x] 5.1 Create the route `app/api/settings`; verify with a simulated API the reading, a change, a request from another site and a failure
- [x] 5.2 Write the client and the reducer of `lib/settings/`; verify with tests the loading, a change, a change that is not saved and the expired session
- [x] 5.3 Create the panel with its two groups; verify with tests the scenarios of `specs/web-settings/spec.md`, including the keyboard
- [x] 5.4 Put its button in the bar and remove the theme buttons and those to sign out from `Home`; verify with tests that opening the panel or changing the language keeps the reply in progress and the draft
- [x] 5.5 Check in the browser, at 390 and 1440 pixels, in both themes and both languages, that no text is cut off and that the contrast is enough
- [x] 5.6 The user reviews the panel and the English texts with the local database; verify that their corrections are applied

## 6. Final check

- [x] 6.1 Run the check command with `--database`, the build and `openspec validate --all --strict`; verify that everything passes
- [x] 6.2 With the local database and the real model: practice English with mistakes and without them, go back to Spanish, try the three tones and a delicate matter, and use the buttons with both languages mixed; restart the API and verify that the settings are kept
- [x] 6.3 The user applies the migration to the hosted database and repeats a short test; verify that a change is kept
- [x] 6.4 Update `README.md`, `docs/structure.md`, the sentence about the language of the interface in `CLAUDE.md` and `openspec/config.yaml`, and the purpose of the spec `web-appearance`; verify that every path exists

## Workflow follow-up

- Update the memory files, archive this change and commit.
