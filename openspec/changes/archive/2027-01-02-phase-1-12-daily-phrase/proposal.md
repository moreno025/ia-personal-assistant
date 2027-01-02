# Proposal

## Why

The user collects phrases that they like, but keeps them in a file that they never open again. Phase 1.12 shows one of them each day in the app, so that they are found without looking for them.

## What Changes

- New tab in the settings panel, "Frases", to add, correct and delete phrases. Each one has a text and, optionally, its author and its work.
- The app shows one phrase each day under the greeting, the same in every device. Without phrases, nothing is shown.
- The phrase is drawn at random: first among those that have never been shown, and then among the half that has gone longest without being shown.
- A phrase can also have an English version, which is shown when the interface is in English. What the user writes in the panel has only one version and is shown as it was written, in both languages of the interface.
- There can be 500 phrases, without repeated texts.
- New endpoints in the API: `GET /phrases`, `POST /phrases`, `PATCH /phrases/{id}`, `DELETE /phrases/{id}` and `GET /phrases/today`.
- The list that the user already has is loaded once, with its English versions, by SQL that is not stored in the repository.

Out of scope:

- Any use of the model: adding phrases by talking, the assistant knowing them, and automatic translations.
- Adding an English version from the panel. Those that were loaded can be corrected there.
- Notifications with the phrase, categories, favorites, searching, and choosing or changing the phrase of today by hand.
- Adding several phrases at once or importing a file in the app.

## Capabilities

### New Capabilities

- `daily-phrase`: the phrases of the user, their limits, how the one of each day is chosen and their endpoints.
- `web-phrases`: the phrase under the greeting and the tab where the user manages them.

### Modified Capabilities

- `web-settings`: the panel has three tabs instead of two.

## Impact

- API: new domain rules, use case, port with two adapters and a router. The chat, the tools and the evals do not change.
- Web app: the main screen, the tabs of the settings panel, a new tab with its client, and its routes to the API.
- Database: one migration with the table `phrases`. It does not change existing data.
- No new dependencies, environment variables or paid services, and no cost of the model.
- Documentation: `README.md`, `docs/requirements.md`, `docs/decisions.md` and `docs/structure.md`.
