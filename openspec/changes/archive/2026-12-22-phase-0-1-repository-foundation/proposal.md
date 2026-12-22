# Proposal

## Why

The assistant will be built over many short conversations. Before writing features, we need a repository that stores its own state, explains its structure and checks its quality with a single command.

## What Changes

- One repository, `ia-personal-assistant`, for `api/`, `web/` and `supabase/`.
- Memory files: `PROGRESS.md` and `docs/` (requirements, decisions and structure).
- A short `CLAUDE.md` that points to those files, and a `README.md`.
- Project context in `openspec/config.yaml`.
- An `api/` skeleton with the hexagonal layers, without FastAPI or features.
- A single check command, also run by GitHub Actions.
- Claude Code permissions: do not read `.env`, and ask before sensitive actions.
- English for everything in the repository, because it will be public.

Out of scope: endpoints and `.env.example` (0.2), the AI model (0.3), Supabase (1.2), `web/` (1.4), publishing to GitHub and deploying.

## Capabilities

### New Capabilities

None. This change adds tooling, documentation and structure: the assistant has no behavior to specify yet. The change declares `skip_specs: true`.

### Modified Capabilities

None.

## Impact

- New files in the root, `docs/`, `api/`, `scripts/`, `.claude/` and `.github/`.
- Python development dependencies: `ruff`, `mypy` and `pytest`, managed with `uv`.
- No external services and no costs.
