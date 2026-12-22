# Design

## Context

`api/` has empty hexagonal layers, strict `mypy` and a test that protects the direction of the imports. There are no runtime dependencies yet. See `proposal.md` for the motivation.

The dependencies below were tried together in a temporary project on Windows with Python 3.13: FastAPI 0.168, Uvicorn 0.58, pydantic-settings 2.16 and httpx2 2.18.

## Goals / Non-Goals

**Goals:**

- Leave a clear place to connect the model adapter in phase 0.3.
- Test the endpoints without starting a server or needing a `.env` file.

**Non-Goals:**

- Creating a use case or a port for `/health`: there is no business rule behind it.
- Splitting the endpoints into several routers while there is only one.

## Decisions

### 1. Three files with one responsibility each

| File | Responsibility |
| --- | --- |
| `api/config.py` | Read and validate the configuration |
| `api/adapters/inbound/http.py` | Create the FastAPI application and its endpoints |
| `api/main.py` | Read the configuration and create `app` with it |

`main.py` is the only file that knows all the parts. Alternative: everything in `main.py`, shorter today, but importing it in a test would require valid configuration.

### 2. A `create_app` function that receives what it needs

`create_app(docs_enabled: bool)` returns the application. Tests can create one for each case, and the adapter does not know about environment variables. Alternative: a global `app` in the adapter, common in small examples, which would read the configuration on import.

### 3. `pydantic-settings` for the configuration

It converts, validates and types the variables with the same library that FastAPI uses. Alternative: `os.environ`, with no dependency, but missing values, types and the `.env` file would have to be handled by hand.

- The path of `.env` is calculated from `config.py`, so it does not depend on the current folder.
- `hide_input_in_errors` is enabled: by default, the error for a missing variable prints the other values received, including keys.
- The `pydantic.mypy` plugin is enabled. Without it, strict `mypy` rejects `Settings()` because it does not know that the values come from the environment.

### 4. `APP_ENV` is required

A default of `development` would be more convenient, but forgetting the variable in production would expose the documentation without any warning. `.env.example` already contains `development`, so the cost is copying one file.

### 5. `fastapi` and `uvicorn`, without `fastapi[standard]`

The API starts with `uv run --directory api uvicorn main:app --reload`. The `standard` extra adds the `fastapi dev` command, but also many packages that are not needed, such as templates, email validation and the FastAPI Cloud client.

### 6. `httpx2` as a development dependency

FastAPI's `TestClient` requires it in the current version of Starlette, which no longer uses `httpx`.

### 7. The architecture test also covers `config`

`application/` must not import `config`: use cases receive values, they do not look for them. `config` is added to the forbidden imports, next to `adapters` and `main`. `domain/` already rejects everything external.

## Risks / Trade-offs

- [A test could read the developer's real `api/.env`] → configuration tests disable the file or use a temporary one, and clear `APP_ENV` first.
- [`.env.example` can fall behind `config.py`] → a test loads the configuration from the example file and compares its variables with the fields of `Settings`.
- [`/health` has no authentication, although the requirements ask for a token on every endpoint] → it returns no data and only runs locally until phase 1.7; phase 1.3 decides whether it stays open.
