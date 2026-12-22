# IA Personal Assistant

A personal AI companion that organizes the day, helps to meet goals and encourages with honesty. It is built for a single user, with Python, FastAPI and hexagonal architecture.

**Status:** phase 0.2 (minimal API) is finished. The API starts locally with a health endpoint. See [PROGRESS.md](PROGRESS.md).

## Planned stack

- **API:** Python and FastAPI
- **Web:** Next.js with TypeScript, as an installable app (PWA)
- **Data, login and cron:** Supabase
- **Deployment:** Vercel

## Getting started

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.13 or later if it is missing.

### Start the API

Create your local configuration from the example. Git ignores `api/.env`.

```bash
cp api/.env.example api/.env
```

Start the API. It restarts when the code changes:

```bash
uv run --directory api uvicorn main:app --reload
```

- Health: <http://127.0.0.1:8000/health>
- Interactive documentation, only in development: <http://127.0.0.1:8000/docs>

| Variable | Required | Values |
| --- | --- | --- |
| `APP_ENV` | Yes | `development` or `production` |

### Check the code

Run every check (format, lint, types and tests) from the root of the repository:

```bash
uv run --project api python scripts/check.py
```

To fix the format:

```bash
uv run --project api ruff format api scripts
```

## Documentation

- [Requirements and phases](docs/requirements.md)
- [Decisions](docs/decisions.md)
- [Repository structure](docs/structure.md)

Changes are planned with [OpenSpec](https://github.com/Fission-AI/OpenSpec) in `openspec/`.
