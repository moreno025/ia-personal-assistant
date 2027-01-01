# Instructions

Private personal AI assistant for one user, in a public repository.

- Start by reading `PROGRESS.md`. Read only what you need from `docs/requirements.md`, `docs/decisions.md` and `docs/structure.md`.
- Write everything in the repository in English, including file names, comments, specs and commits. Talk to the user in Spanish. The app interface is in Spanish and English.
- One phase is one OpenSpec change. Do not apply a proposal until the user approves it.
- Dependencies point inwards: `adapters` -> `application` -> `domain`.
- Do not write unnecessary comments in the code. Keep one only if the code would be misread or broken without it; reasons go in `design.md`.
- Check your work with `uv run --project api python scripts/check.py`.
- Never read `.env` files or write secrets or personal data in the repository.
- Ask before pushing, deploying, deleting data or adding paid services.
- The user runs every command that reads or changes a database, local or hosted: give them the command and wait for the result.
