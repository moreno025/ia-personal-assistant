# Tasks

## 1. Hosted project

- [x] 1.1 The user creates the hosted project on the free plan, in the EU, with registration and automatic exposure of tables disabled, and creates its user; verify that there is no cost, that the region is in the EU and that it has no tables yet

## 2. Local database

- [x] 2.1 Ask the user to start Docker Desktop, run `npx supabase@3.7.0 init` and adjust `supabase/config.jsonc` (unused services and user registration disabled); verify that `npx supabase@3.7.0 start` works and that Git ignores the local files of the CLI
- [x] 2.2 Add to `.claude/settings.json` the confirmation for `db push`, `db reset` and `--remote` when the CLI runs with `npx`; verify that the patterns match the commands of this change
- [x] 2.3 Create the migration with `npx supabase@3.7.0 migration new`: tables, checks, indexes, RLS, grants and policies of the design; verify that it applies with `migration up` and that `db advisors` reports no security problem
- [x] 2.4 Create `supabase/seed.sql` with an invented user for development; verify that it exists and that running it again does not fail
- [x] 2.5 Write the pgTAP tests in `supabase/tests/`; verify that `anon` and `authenticated` are rejected, that with a temporary grant each user reaches only their own rows, also when changing the owner, and that the checks reject a wrong status, a week with time and a week that does not start on Monday

## 3. Configuration

- [x] 3.1 Add `postgrest` with `uv add`; verify that the check command still passes
- [x] 3.2 Add `SUPABASE_URL`, `SUPABASE_SECRET_KEY` and `USER_ID` to `api/config.py`, `api/.env.example` and the table in `README.md`; verify with tests the missing and empty values, HTTP outside the local machine, a wrong UUID, and that no error shows the value

## 4. Tasks

- [x] 4.1 Add `delete` to the port, `MemoryTasks` and `Tasks`; verify with tests a pending task, a done one, an unknown one, and that the others do not change
- [x] 4.2 Add `times_postponed` to `Task` and count it in `Tasks.move`; verify with tests a later day, an earlier one, only the time, from a week to its day and to the next week, and completing
- [x] 4.3 Create `application/storage.py`, `supabase_client.py` and `supabase_tasks.py`; verify with a simulated connection that the key only goes in `apikey`, that every request filters by user, that errors and timeouts become `StorageUnavailableError`, that nothing is retried, and that an identifier that is not a UUID makes no request
- [x] 4.4 Run the same behavior tests for `MemoryTasks` and `SupabaseTasks`; verify that both pass, and that tasks of another user cannot be read, changed or deleted

## 5. Tests of the database in the check command

- [x] 5.1 Add `--database` to `scripts/check.py`, with the address and key of `supabase status`; verify that it runs pgTAP and the adapter tests, that it fails with a clear message if the database is stopped, and that without the option no Docker is needed
- [x] 5.2 Verify that `--database` uses the local database even if the environment variables of the API contain another address
- [x] 5.3 Add the second job to `.github/workflows/check.yml`, with actions pinned like the existing ones; verify its commands locally and record in `PROGRESS.md` that it has not run on GitHub
- [x] 5.4 Document in `README.md` how to start and stop the database and run its tests; verify that the commands work as written

## 6. History

- [x] 6.1 Create `application/history.py` and `memory_history.py`; verify with tests the order, the limit, the empty history and that a pair is stored together
- [x] 6.2 Create `supabase_history.py`; verify that it passes the same tests as the memory one against the local database, that instants are in UTC, and that messages of another user are not returned
- [x] 6.3 Send the previous messages from `Chat`, with the date of those of the user, and store each answered message; verify with a fake model 30 stored messages, the first message, a date of another day around midnight, and that a failed message stores nothing
- [x] 6.4 Translate `AssistantMessage` in the Anthropic adapter; verify with a simulated connection the exact body of a request with history and tools
- [x] 6.5 Turn storage errors into 503 with `changes_saved` when it applies; verify with tests a failure while reading the history (the model is not called), in a tool that reads, in a tool that changes, and while storing the reply
- [x] 6.6 Update the instructions: remove that it does not remember, and add short questions and looking up the tasks; verify with tests that no sentence contradicts the new behavior

## 7. Deletion

- [x] 7.1 Add `delete_task` and the confirmation of the design, following the `new-tool` skill; verify with tests the first request, two requests in one message, the confirmation, another task, two tasks, an expired request and a task deleted meanwhile
- [x] 7.2 Show the tasks waiting for confirmation in the current part of the instructions; verify with tests that they appear only in the next message, with their identifiers
- [x] 7.3 Remove "You cannot delete tasks yet" and add how to ask for confirmation; verify that the tests of tools and instructions pass

## 8. Cache and cost

- [x] 8.1 Separate `Instructions` into its fixed and current parts and add the cache marks in the adapter; verify with a simulated connection the exact body, and with two different times that the tools and the fixed part are identical
- [x] 8.2 Add the cached tokens to `ModelReply` and to the log, with the total as input; verify with tests a reply that reads, one that writes and one without cache

## 9. Connection, evals and skill

- [x] 9.1 Connect the Supabase adapters in `api/main.py` and raise the log level of `httpx`; verify with tests that the log has no identifier of the user, address, title, message or key, also when Postgres rejects a row
- [x] 9.2 Extend `Case` and replace the four cases of the design; verify with a fake model that the evals work without a database and that a deletion without confirmation fails
- [x] 9.3 Create `.claude/skills/supabase-migration/SKILL.md`: create, RLS and grants, test, advisors, and apply to the hosted database; verify that following it matches the migration of this change
- [x] 9.4 Record in `docs/decisions.md` the two databases, the access with the secret key, the confirmation in code and the 20 messages; verify that they agree with the specs

## 10. Final check

- [x] 10.1 Run the check command with and without `--database`, and `openspec validate --all --strict`; verify that everything passes
- [x] 10.2 With the approval of the user for the cost, run the evals; verify that all pass, and write in `design.md` the measured cost and update the problem of `PROGRESS.md`
- [x] 10.3 From `/docs`, with the local database: create a task, restart the API, ask for it, request its deletion, restart again and confirm; verify the task and the history in the database, and that the second message reads from the cache
- [x] 10.4 From `/docs`, check by hand "Mañana tengo que comprar pan" and moving a task from the week to a day; verify that both behave as in the specs
- [x] 10.5 With the approval of the user, link the project and apply the migrations with `db push --remote`; verify that `migration list --remote` matches the local ones and that the security advisors report no problem
- [x] 10.6 With the variables of the hosted project set only for this test, create an invented task, restart and ask for it; verify that it is only in the hosted database and that a request with the public key is rejected

## Workflow follow-up

- Update the memory files, archive this change and commit.
