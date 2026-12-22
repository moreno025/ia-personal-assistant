# IA Personal Assistant

A personal AI companion that organizes the day, helps to meet goals and encourages with honesty. It is built for a single user, with Python, FastAPI and hexagonal architecture.

**Status:** phase 0.1 (repository foundation) is finished. There is no app to run yet. See [PROGRESS.md](PROGRESS.md).

## Planned stack

- **API:** Python and FastAPI
- **Web:** Next.js with TypeScript, as an installable app (PWA)
- **Data, login and cron:** Supabase
- **Deployment:** Vercel

## Getting started

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.13 or later if it is missing.

Run every check (format, lint, types and tests) from the root of the repository:

```bash
uv run --project api python scripts/check.py
```

To fix the format:

```bash
uv run --project api ruff format api scripts
```

No environment variables are needed yet.

## Documentation

- [Requirements and phases](docs/requirements.md)
- [Decisions](docs/decisions.md)
- [Repository structure](docs/structure.md)

Changes are planned with [OpenSpec](https://github.com/Fission-AI/OpenSpec) in `openspec/`.
