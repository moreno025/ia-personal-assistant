# IA Personal Assistant

A personal AI companion that organizes the day, helps to meet goals and encourages with honesty. It is built for a single user, with Python, FastAPI and hexagonal architecture.

**Status:** phase 1.1 (task tools) is finished. The API runs locally and manages tasks by conversation, still in memory and without history. See [PROGRESS.md](PROGRESS.md).

## Planned stack

- **API:** Python and FastAPI
- **Model:** Claude Sonnet 5.6, through the API of Anthropic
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

The chat uses the API of Anthropic, which is a paid service. In the [Claude Console](https://platform.claude.com):

1. Create an account and [add credit](https://platform.claude.com/spending/billing).
2. Set a [monthly spending limit](https://platform.claude.com/spending/spend-limits) of 10 USD.
3. Create an API key and write it in `ANTHROPIC_API_KEY`, only in `api/.env`. If it is also defined in the system, that value takes precedence and other tools could use it.

Start the API. It restarts when the code changes:

```bash
uv run --directory api uvicorn main:app --reload
```

- Health: <http://127.0.0.1:8000/health>
- Interactive documentation, only in development: <http://127.0.0.1:8000/docs>

To try the chat, open the documentation, choose `POST /chat` and "Try it out", write a message such as "Mañana tengo dentista a las 10" and press "Execute". The assistant can create, view, move and complete tasks. Each message is answered on its own, without history, and the tasks are lost when the API restarts, also when `--reload` detects a change. If the response is a 503 error, the terminal shows the cause.

| Variable | Required | Values |
| --- | --- | --- |
| `APP_ENV` | Yes | `development` or `production` |
| `ANTHROPIC_API_KEY` | Yes | Secret key of the Claude Console |
| `CHAT_MODEL` | Yes | Anthropic model that replies, such as `claude-sonnet-5-6` |
| `TIME_ZONE` | Yes | Time zone of the user, with its IANA name, such as `Europe/Madrid` |

### Check the code

Run every check (format, lint, types and tests) from the root of the repository:

```bash
uv run --project api python scripts/check.py
```

To fix the format:

```bash
uv run --project api ruff format api scripts
```

### Evaluate the assistant

The tests use a fake model. The evals send example phrases to the real one and check the resulting tasks. Run them after changing the instructions, the tools or the model. A full run costs about 0.23 USD, so the command above does not include them:

```bash
uv run --directory api python -m evals.run
```

`--repeat 3` runs each case three times, and `--only no_day` runs a single case.

## Documentation

- [Requirements and phases](docs/requirements.md)
- [Decisions](docs/decisions.md)
- [Repository structure](docs/structure.md)

Changes are planned with [OpenSpec](https://github.com/Fission-AI/OpenSpec) in `openspec/`.
