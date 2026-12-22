# Design

## Context

The repository only contains what `openspec init` generated. The development machine runs Windows 11 with Python 3.13, Node 24 and `uv`. See `proposal.md` for the motivation.

## Goals / Non-Goals

**Goals:**

- Resume the project in a new conversation by reading `PROGRESS.md` first.
- Make the checks fail when a hexagonal layer rule is broken.
- Use the same command on Windows and in GitHub Actions (Linux).

**Non-Goals:**

- Creating empty folders for `web/` or `supabase/`.
- Defining ports or entities before they are needed.

## Decisions

### 1. One repository

A single change can touch the API, the web app and the database, with one memory and one set of specs. Two repositories would separate deployments further, but would split that information.

### 2. `adapters/inbound` and `adapters/outbound`

The original plan used `in/` and `out/`, but `in` is a reserved word in Python, so `from adapters.in import x` is a syntax error.

### 3. `uv` for Python

It manages the Python version, the environment and the dependencies, and generates `uv.lock`, the equivalent of `package-lock.json`. Alternative: `pip` and `venv`, which ship with Python but do not provide an equivalent locking workflow on their own.

### 4. `mypy` in strict mode

The project starts from scratch, so strictness is cheap now. Alternative: `pyright`, also valid; both are not needed.

### 5. `scripts/check.py` as the single command

It runs with `uv run --project api python scripts/check.py`. It calls `ruff format --check`, `ruff check`, `mypy` and `pytest`, and returns an error if any of them fails. It will include `web/` from phase 1.4. Alternatives: `make`, which does not ship with Windows, and npm scripts, which would add a root `package.json` that is not needed yet.

### 6. A test protects the architecture

`api/tests/test_architecture.py` reads the imports. It fails if `domain/` imports another layer or an external library, or if `application/` imports `adapters/`. A rule that is only documented ends up being broken without anyone noticing.

### 7. Permissions in `.claude/settings.json`

Reading `.env` files is denied. `git push`, deployments and remote database changes require confirmation. `.env.example` stays readable.

### 8. English for everything in the repository

The repository will be public, so files, file names, code, comments, specs, skills and commit messages are in English. Conversations with the user and the app interface stay in Spanish.

## Risks / Trade-offs

- [Permissions do not cover every way to read a file from the terminal] → Git ignores `.env`, `CLAUDE.md` repeats the rule and keys will have a spending limit.
- [GitHub Actions cannot be tested without publishing the repository] → the same command is tested locally; the remote run is recorded as pending in `PROGRESS.md`.
- [A public repository exposes its whole history, not only its current files] → secrets and personal data are reviewed before every commit.
