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
| 2026-12-22 | Only `api/main.py` reads the configuration, and passes each part what it needs | Use cases and adapters can be tested without environment variables |
| 2026-12-22 | A required variable has no default: the API does not start without it | An oversight is noticed at startup, not in the middle of a request |
| 2026-12-22 | The interactive documentation is not available in production | The app is private and does not need to describe its endpoints to anyone else |
| 2026-12-22 | The model provider is Anthropic, with Claude Sonnet 5.6 (`claude-sonnet-5-6`) | It fits a personal assistant and the monthly limit for now; the model changes with `CHAT_MODEL`, and the cost is reviewed with real token counts |
| 2026-12-22 | The log never contains messages, replies or keys, only token counts and errors | The conversations are private |
