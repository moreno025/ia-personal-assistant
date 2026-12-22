# Decisions

Project-wide decisions, newest last. Decisions of a single change live in its `design.md`.

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-12-22 | One repository for the API, the web app and the database | One change can touch all of them, with one memory and one set of specs |
| 2026-12-22 | The adapter folders are `inbound/` and `outbound/`, not `in/` and `out/` | `in` is a reserved word in Python and cannot be imported |
| 2026-12-22 | `uv` manages Python and its dependencies | It locks exact versions, like npm does with `package-lock.json` |
| 2026-12-22 | `mypy` in strict mode checks the types | The project starts from scratch, so strictness is cheap now |
| 2026-12-22 | Everything in the repository is in English: files, names, code, comments, specs and commits | It will be a public GitHub repository. The app interface and the conversations with the user stay in Spanish |
| 2026-12-22 | The AI model costs 10 EUR per month at most | It is a personal project. The provider is chosen in phase 0.3, with current prices and this limit |
