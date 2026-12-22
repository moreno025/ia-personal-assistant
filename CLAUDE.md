# Instructions

Private personal AI assistant for one user, in a public repository.

- Start by reading `PROGRESS.md`. Read only what you need from `docs/requirements.md`, `docs/decisions.md` and `docs/structure.md`.
- Write everything in the repository in English, including file names, comments, specs and commits. Talk to the user in Spanish. The app interface is in Spanish.
- One phase is one OpenSpec change. Do not apply a proposal until the user approves it.
- Dependencies point inwards: `adapters` -> `application` -> `domain`.
- Check your work with `uv run --project api python scripts/check.py`.
- Never read `.env` files or write secrets or personal data in the repository.
- Ask before pushing, deploying, deleting data or adding paid services.
