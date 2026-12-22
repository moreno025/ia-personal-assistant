# Proposal

## Why

Tasks disappear when the API restarts and the assistant forgets each message as soon as it answers it. It cannot be used day to day, understand an answer to its own question, or ask for confirmation before deleting something.

## What Changes

- Tasks and messages are stored in Supabase and survive a restart. `MemoryTasks` remains for tests and evals.
- Versioned migrations create the `tasks` and `messages` tables, with RLS and without access for the public roles.
- Two databases with the same migrations: a local one, for development and tests, and a hosted one on the free plan, in the EU, checked with invented data.
- The assistant remembers the last 20 messages of a single continuous conversation. All of them are stored.
- `delete_task`, with a confirmation that the code enforces: the first request never deletes, and only the next message of the user can confirm it.
- Each task counts how many times it has been postponed. Nothing uses it until stage 2, but it cannot be reconstructed later.
- Prompt caching, so that the history fits in the limit of 10 EUR per month, and cached tokens in the log.
- A `supabase-migration` skill, and tests of the database that run with their own option of the check command.
- New required variables: `SUPABASE_URL`, `SUPABASE_SECRET_KEY` and `USER_ID`. **BREAKING** for local setup: `api/.env` needs them, and the API needs a running database.

Out of scope:

- Login, access tokens and 401 or 403 responses (1.3). Until then the API only runs locally, also when it uses the hosted database.
- Deployment (1.7), and moving data between the local and the hosted database.
- The other tables of the data model. Each one arrives in the phase that uses it.
- Endpoints to read the history or manage tasks (1.4 and 1.5), deleting the history, and a recycle bin for tasks.
- Long-term memory (`memories`), summaries of old messages and RAG.

## Capabilities

### New Capabilities

- `data-storage`: where the data of the user lives, who can access it and how its structure changes.
- `chat-history`: which messages are stored and what the assistant remembers of them.

### Modified Capabilities

- `tasks`: they survive a restart, can be deleted and count how many times they are postponed.
- `assistant-tools`: deletion with confirmation, and questions that can be answered in the next message.
- `assistant-evals`: a case can include previous messages.
- `chat`: messages are no longer independent; new error when the data is not available; cached tokens; more private data left out of the log.
- `api-configuration`: address and key of the database, and identifier of the user.

## Impact

- New code: `supabase/` (configuration, migrations, seed and tests), `api/application/history.py`, `api/application/storage.py`, the Supabase adapters and the in-memory history in `api/adapters/outbound/`, and their tests.
- Modified code: `api/domain/task.py`; `chat.py`, `model.py`, `tasks.py` and `task_tools.py` in `api/application/`; `anthropic_model.py`, `memory_tasks.py`, `http.py`, `config.py`, `main.py`, `api/evals/`, `scripts/check.py` and the GitHub Actions workflow.
- New dependency: `postgrest`, the official Supabase client for the data API. New tools: Docker Desktop and the Supabase CLI, run with `npx`.
- External service: one Supabase project on the free plan, created by the user. Free projects pause after about a week with little activity.
- Documentation: `README.md`, `docs/decisions.md` and `docs/structure.md`. New skill in `.claude/skills/supabase-migration/`, and permissions in `.claude/settings.json`.
- Cost: more input tokens because of the history, compensated by the cache. It is measured with the evals.
