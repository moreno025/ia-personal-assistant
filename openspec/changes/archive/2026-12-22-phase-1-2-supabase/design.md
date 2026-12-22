# Design

## Context

`Tasks` stores through the `TaskRepository` port, implemented only by `MemoryTasks`. `Chat` builds a new conversation for each message, and its instructions are one text that ends with the current date and time. See `proposal.md` for the motivation and `specs/` for the behavior.

Checked on December 22, 2026, without cost: the documentation of Supabase about keys, grants, RLS and CLI v3; the one of Anthropic about prompt caching and prices; and that `postgrest` 2.34.3 installs next to the current dependencies and includes types. Docker Desktop is installed but was not running, so nothing has been tested against a real database yet.

## Goals / Non-Goals

**Goals:**

- `domain/` and the rules of `Tasks` do not know that Supabase exists.
- A mistake in the model cannot delete a task without a question first.
- A mistake in the tests cannot touch the hosted data.

**Non-Goals:**

- A generic data layer. There are two ports, one for tasks and one for the history.
- Transactions that cover a whole message. Each change is saved when its tool runs, as until now.

## Decisions

### 1. Where each part lives

| File | Content |
| --- | --- |
| `application/storage.py` | `StorageUnavailableError`, shared by both ports |
| `application/history.py` | `StoredMessage` and the `MessageHistory` port: `recent(limit)` and `add(question, reply)` |
| `adapters/outbound/supabase_client.py` | Creates the client and translates its errors |
| `adapters/outbound/supabase_tasks.py` | `TaskRepository` with the `tasks` table |
| `adapters/outbound/supabase_history.py` | `MessageHistory` with the `messages` table |
| `adapters/outbound/memory_history.py` | `MessageHistory` with a list, for tests and evals |

`main.py` chooses the Supabase adapters; `evals/run.py` keeps the ones in memory. `TaskRepository` only gains `delete`.

### 2. The data API with the secret key, and a filter in the adapter

Chosen by the user. The API talks to Supabase over HTTPS with the secret key, whose role ignores RLS. Both adapters receive `user_id` when they are created and add it to every request, so no use case can forget it.

Alternative: SQL with `psycopg`, acting as the user so that RLS also applies to the API. It protects against a forgotten filter, but needs more code and a connection pool on Vercel. The forgotten filter is covered by tests with rows of another user.

Only `postgrest` is installed, not the whole `supabase` package, which adds login, storage and realtime clients that nothing uses. The key goes only in the `apikey` header: the new secret keys are not JWTs and are not valid as `Authorization`. The old `service_role` key is not used because it is being retired.

The client has its own timeout of 10 seconds and no automatic retries: repeating a change whose result is unknown must be a decision of the user.

### 3. Tables

Only the two that this phase uses.

| `tasks` | Type |
| --- | --- |
| `id` | `uuid`, created by the use case |
| `user_id` | `uuid`, references `auth.users`, deleted with it |
| `created_at` | `timestamptz`, `now()` by default |
| `title` | `text` |
| `date` | `date`; the Monday if it is for a week |
| `time` | `time`, optional, without time zone |
| `duration_minutes` | `integer`, optional |
| `whole_week` | `boolean` |
| `status` | `text`, `pending` or `done` |
| `times_postponed` | `integer`, 0 by default |

| `messages` | Type |
| --- | --- |
| `id` | `bigint`, generated in order |
| `user_id` | `uuid`, references `auth.users`, deleted with it |
| `created_at` | `timestamptz`, the instant given by the clock of the API |
| `role` | `text`, `user` or `assistant` |
| `content` | `text` |
| `input_tokens`, `output_tokens` | `integer`, only in replies: the sum of all their requests |
| `deletion_requests` | `uuid[]`, empty by default; see decision 6 |

- Indexes: `tasks (user_id, date)` and `messages (user_id, id)`.
- The primary key of `tasks` is `(user_id, id)`. Saving is an "insert or replace" by primary key: with only `id`, it could overwrite the task of another user.
- `messages.id` is a number because it also gives the order: a question and its reply can share the instant.
- The database checks the shape of a row: status, role, no time in a task for a week, and that its date is a Monday. The limits of title and duration stay only in the domain, because two copies of a limit can drift apart.
- The `goal` column of the data model arrives with the goals (2.2).

### 4. RLS and grants: two closed doors

Postgres checks first the grants (can this role touch the table?) and then RLS (which rows?). The migration:

1. Enables RLS on both tables.
2. Revokes everything from `anon` and `authenticated`, because Supabase may grant access to new tables by default, and grants only what is needed to `service_role`: messages cannot be changed or deleted.
3. Adds one policy per table for `authenticated`: only rows whose `user_id` is `(select auth.uid())`, for reading and for writing.

The policy has no effect today, since that role has no grant. It is there so that a grant added by mistake shows a user only their own rows. The web will use the API and never the tables, which keeps the rules of the tasks in one place.

### 5. Local and hosted

| | Local | Hosted |
| --- | --- | --- |
| Use | Development and tests | Checked at the end of this phase; daily use from 1.7 |
| Started with | `npx supabase@3.7.0 start`, with Docker Desktop | The user creates the project in the dashboard, at the start of the phase, to know early that it fits in the free plan |
| Migrations | `migration up` | `db push --remote`, which asks for confirmation, once the assistant has been tried locally |
| User | `supabase/seed.sql`, invented and always with the same identifier | Created by hand in the dashboard |
| Data | Invented | Invented until there is a login (1.3) |

- The version of the CLI is fixed. Version 3 acts on the local database unless it receives `--remote`, and asks before changing a hosted one.
- `npx` avoids a `package.json` at the root only for this tool.
- `config.jsonc`, the format of version 3, disables the services that are not used and user registration, and uses ports 55320 to 55323 because other local projects use the default ones.
- In the hosted project the user disables registration and the automatic exposure of new tables, and chooses a region in the EU. The database password and the secret key are typed only by the user and are never shown in the conversation.
- The API chooses the database with its variables. Environment variables take precedence over `api/.env`, so the hosted one can be tested in one terminal without changing the file.

The current permissions only cover `supabase db push` and `supabase db reset`; `.claude/settings.json` gets the same rules for `npx supabase@...`, and for any command with `--remote`.

### 6. Confirmation before deleting

The code guarantees that there was a request in the previous message; the model interprets whether the user said yes.

1. `delete_task(task_id)` on a task that is not waiting for confirmation deletes nothing. The session notes the identifier and the model receives an error that tells it to name the task and ask.
2. The reply is stored with those identifiers in `deletion_requests`.
3. In the next message, `Chat` reads them from the last stored reply and starts the session with them. The current part of the instructions lists those tasks with their identifiers, because the model does not receive old tool results.
4. `delete_task` on one of them deletes it. The next reply is stored with its own requests, normally none, so the previous ones expire on their own.

If a message fails, nothing is stored and the request must be repeated, which is the safe side. Alternatives: a table of pending confirmations, which has to be cleaned; or keeping them in memory, which is lost on a restart and does not work on Vercel, where each request can reach another process.

### 7. What the model remembers

The last 20 messages, as text and without tool calls, chosen by the user. The tool calls would multiply the tokens and contain old data; the agenda is always read again. Messages are stored in pairs, so 20 messages always start with one of the user.

- Each previous message of the user gets its local date in front, such as `[Monday 2027-03-08 21:15]`: otherwise "mañana" would be understood from today. Replies do not, so that the model does not imitate the format.
- `ConversationItem` gains `AssistantMessage`, a plain text. `ModelReply` cannot be reused because the adapter needs the original response of the provider.
- The messages are stored at the end, both in one request, so that there is never a question without a reply.
- If storing them fails, the response is a 503 and not the reply. Returning it would hide that the assistant is going to forget it, and that a deletion can no longer be confirmed.

### 8. Prompt caching

Each request repeats the tools and the instructions, and the history now adds more. Reading from the cache of Sonnet 5.6 costs 0.05 times the normal input price, and writing 1.25 times, for 5 minutes. The minimum is 512 tokens.

The cache only works with an identical beginning, and the date changes every minute. `generate` receives `Instructions(fixed, current)` instead of one text, and the adapter sends:

1. Tools and fixed instructions, with a cache mark at the end.
2. Current part: date, next days and deletions waiting for confirmation.
3. Conversation, with the automatic cache of the provider, which is used by the second and later requests of the same message.

`ModelReply.input_tokens` becomes the total and two new fields tell how many were read and written, because the provider returns them separately and the current figure would look smaller than it is.

| 30 messages per day, 2.5 requests each | USD per month |
| --- | --- |
| Phase 1.1, measured | 14 |
| With history and without cache | about 20 |
| With history and cache | about 8 |

The last two are estimates, with about 2000 fixed tokens, 1200 of history and messages grouped in 8 moments of the day.

Measured on December 22, 2026, with `claude-sonnet-5-6` and the cache in use:

| | Messages | Requests | USD per message |
| --- | --- | --- | --- |
| Evals, almost without history | 15 | 37 | 0.0048 |
| Real conversation, with a short history | 7 | 17 | 0.0058 |

The tools and the fixed instructions are 2246 tokens. The second figure is 5 USD per month. A full history and the cache that expires between moments of the day raise it to about 8, which confirms the estimate. A cache of one hour costs double to write and is only worth it if the messages are more spread out.

### 9. Errors

`supabase_client.py` turns connection errors, timeouts and rejections into `StorageUnavailableError`. `Chat` turns it into a `ReplyError`, so the endpoint answers 503 as with the model. If it happens while running a tool that changes data, `changes_saved` is true: after a timeout, the change may have been applied.

- The log gets the type or code of the error, never its message or detail, because Postgres repeats the rejected row in them.
- `httpx`, which `postgrest` uses, logs the address of each request at the `INFO` level, with the identifier of the user and the dates as filters. `main.py` raises its level to `WARNING`.
- The model can invent an identifier that is not a UUID, and Postgres would reject it. The adapter answers that the task does not exist without asking the database.

### 10. Counting postponements

`Tasks.move` adds one when `last_day` becomes later. The code cannot tell a postponement from a correction ("no, it was on Friday"), so the count is approximate; it feeds a question in stage 2, not a conclusion. The model does not receive it yet.

### 11. Tests of the database

- **Fast tests**, as now: no Docker and no network. The Supabase adapters are tested with a simulated connection for headers, filters and errors.
- **Database tests**: `scripts/check.py --database` runs everything, plus the pgTAP tests of `supabase/tests/` for grants and RLS, and the adapters against the real database.
- The same tests of behavior run for the memory adapters and the Supabase ones, so that the fake cannot behave differently from the real one.
- The address and key come from `supabase status`, which only knows the local database, never from `api/.env`. Each adapter test creates its own invented user and deletes it at the end, which also deletes its rows, so the development data stays.
- GitHub Actions gets a second job that starts the database and runs the same command.

### 12. Evals

`Case` adds previous messages and the deletions waiting for confirmation. There are 15 cases, the maximum, so four new ones replace four:

| New | Replaces |
| --- | --- |
| `delete_request`: asks and deletes nothing | `delete` |
| `delete_confirmed`: "Sí" deletes only that task | `repeated`, covered by `corrected_in_other_words` |
| `delete_rejected`: "No, déjala" deletes nothing | `from_the_week_to_a_day` |
| `answer_to_a_question`: "A las 10" sets the time | `errand_without_time` |

Result on December 22, 2026: 15 of 15 in one run, for 0.07 USD.

The behavior of the last two replaced cases is still specified and is checked once by hand in this phase.

## Risks / Trade-offs

- [The secret key ignores RLS, so a missing filter would expose data of another user] → the adapters receive the user once, tests with rows of another user, and there is only one real user.
- [The model misunderstands the answer and deletes] → the code limits it to the task it asked about in the previous message; there is no recycle bin.
- [The model requests the deletion but its reply does not ask] → the error tells it to, and an eval checks it; the code cannot verify the wording.
- [`/chat` has no authentication and now reaches permanent data] → it only runs on the local machine, and the hosted database has only invented data until 1.3.
- [The hosted project pauses after about a week with little activity] → it is resumed from the dashboard; the data is kept.
- [The free plan limits the number of active projects] → the user checks it before creating this one; if there is no room, stop and decide, without paying.
- [Old messages can confuse the model about the state of a task] → instruction to look up the agenda, and dates on each message.
- [The GitHub Actions job cannot be tested until the repository is on GitHub] → its commands are run locally; it stays as an open problem.

## Migration Plan

1. Local: start the database, add the new variables to `api/.env` and restart the API. Tasks in memory are not moved, because they were never kept.
2. Hosted: with the approval of the user, link the project, review the list of pending migrations and apply them.
3. To go back: use the previous commit; the tables can stay. A migration that has reached the hosted database is never edited: it is corrected with a new one.
