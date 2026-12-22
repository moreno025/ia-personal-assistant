# Proposal

## Why

The repository has the hexagonal layers but nothing that runs. Before connecting the AI model in phase 0.3, we need an API that starts locally and a safe way to give it configuration and, later, keys.

## What Changes

- A minimal FastAPI application with one endpoint, `GET /health`, that confirms the API is running.
- `api/main.py`, the entry point that connects configuration and adapters.
- Configuration read from environment variables, or from `api/.env` during development. If a value is missing or invalid, the API does not start and says which one.
- One variable for now, `APP_ENV` (`development` or `production`). The interactive documentation is only available in `development`.
- `api/.env.example`, stored in Git with every variable and no secrets. `.env` is already ignored since phase 0.1.
- `README.md` explains how to configure and start the API.

Out of scope: `POST /chat`, the model and its key (0.3), Supabase (1.2), authentication (1.3), CORS and `web/` (1.4), and deployment (1.7).

## Capabilities

### New Capabilities

- `api-health`: how to find out whether the API is running.
- `api-configuration`: how the API receives, validates and protects its configuration, and what depends on the environment.

### Modified Capabilities

None.

## Impact

- New files: `api/main.py`, `api/config.py`, `api/adapters/inbound/http.py`, `api/.env.example` and their tests.
- Modified files: `api/pyproject.toml`, `api/uv.lock`, `api/tests/test_architecture.py` and `README.md`.
- New dependencies: `fastapi`, `uvicorn` and `pydantic-settings`; `httpx2` for development only.
- No external services and no costs.
