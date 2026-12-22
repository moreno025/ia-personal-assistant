# Tasks

## 1. Dependencies

- [x] 1.1 Add `fastapi`, `uvicorn` and `pydantic-settings`, and `httpx2` for development, with `uv add`; verify that `uv sync --locked --project api` succeeds
- [x] 1.2 Enable the `pydantic.mypy` plugin and add `config` and `main` to the first-party modules of Ruff; verify that the check command passes

## 2. Configuration

- [x] 2.1 Create `api/config.py` with `Settings` and the required variable `APP_ENV`; verify with tests that it covers a value from a file, precedence of the environment, a missing value, a value not allowed and an error that does not reveal the value
- [x] 2.2 Create `api/.env.example`; verify with a test that it is valid and has the same variables as `Settings`, and with `git check-ignore` that `api/.env` is ignored and the example is not
- [x] 2.3 Forbid `application/` from importing `config` in `api/tests/test_architecture.py`; verify with a new sample case that the import is detected

## 3. HTTP application

- [x] 3.1 Create `create_app` in `api/adapters/inbound/http.py` with `GET /health`; verify with a test the status 200 and the exact body
- [x] 3.2 Serve the documentation only when `docs_enabled` is true; verify with tests that `/docs` returns 200 when enabled, and that `/docs`, `/redoc` and `/openapi.json` return 404 when disabled
- [x] 3.3 Create `api/main.py`, which enables the documentation only in `development`; verify with a test for each environment
- [x] 3.4 Explain in `README.md` how to create `api/.env` and start the API; verify that the documented commands work as written and that `/health` and `/docs` respond on `127.0.0.1:8000`

## 4. Final check

- [x] 4.1 Run the single check command, without `api/.env` and without `APP_ENV`, as in GitHub Actions; verify that it passes
- [x] 4.2 Run `openspec validate --all --strict`; verify that it finishes without errors

## Workflow follow-up

- Update the memory files, archive this change and commit.
