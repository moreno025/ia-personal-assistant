# Tasks

## 1. Time zone

- [x] 1.1 Add `tzdata` with `uv add`; verify that `uv sync --locked --project api` succeeds and that `ZoneInfo("Europe/Madrid")` loads on Windows
- [x] 1.2 Add `TIME_ZONE` to `api/config.py`, `api/.env.example` and the table in `README.md`; verify with tests that a missing, empty or unknown zone is rejected without showing the value, and that the example is valid once the key is filled in

## 2. Tasks

- [x] 2.1 Create `api/domain/task.py` with `Task` and its rules; verify with tests the limits of title and duration, on both sides of each limit
- [x] 2.2 Create `api/application/tasks.py` with the `TaskRepository` port, and `api/adapters/outbound/memory_tasks.py`; verify with tests that the adapter adds, finds, replaces and lists by range, and returns nothing for an unknown identifier
- [x] 2.3 Add create and agenda to `Tasks`; verify with a fixed clock the missing date, yesterday, earlier today, midnight in Madrid, the order, the empty range, and ranges of 31 and 32 days
- [x] 2.4 Add move and complete to `Tasks`; verify with tests that what is not given is kept, and the cases of nothing to change, task done, unknown task and completing twice

## 3. Tools

- [x] 3.1 Create `api/application/model.py` with the port and its types, moved from `chat.py` and extended for tools; verify that types and existing tests pass
- [x] 3.2 Create `api/application/task_tools.py` with the four tools; verify with tests the result of each one, that `25:00`, `10:00:00Z`, an extra argument and an unknown tool return an error without changing anything, and that every schema only uses keywords accepted by strict mode

## 4. Model adapter

- [x] 4.1 Send the tools and the conversation from `api/adapters/outbound/anthropic_model.py`; verify with a simulated connection the exact body of a second request: strict tools, the first response unchanged with its reasoning, and all the results in one message with their errors marked
- [x] 4.2 Translate tool calls and stop reasons; verify with tests that only `tool_use` asks for tools and that `max_tokens`, `refusal` and `schema_enforcement_failed` are incomplete

## 5. Conversation with tools

- [x] 5.1 Write the new instructions, with the date, the time and the next 14 days; verify with a fixed clock their content and that they change after midnight
- [x] 5.2 Add the loop to `Chat`; verify with a fake model a reply without tools, two chained tools, two calls in one response, a failed tool that reaches the model as an error, and that unfinished responses run nothing
- [x] 5.3 Add both limits; verify with tests that call 11 changes nothing and that there is no seventh request
- [x] 5.4 Add `changes_saved` to the errors and its text to the endpoint; verify with tests a failure after creating, after only reading, and that the task still exists
- [x] 5.5 Log the name and outcome of each tool; verify with tests that the log has no title, date, argument or name invented by the model
- [x] 5.6 Connect everything in `api/main.py`; verify with a fake model that a task created in one request appears in the next one
- [x] 5.7 Reject identical pending tasks in `Tasks`; verify with tests the same title with other capital letters, another time, both without time, and one already done
- [x] 5.8 Show the unseen pending tasks of the day before creating another one; verify with tests that the first call saves nothing, that the second one saves, that calls of the same reply do not count as seen, that several new tasks need no extra request, and that each message starts again
- [x] 5.9 Add tasks for a week to `Task`, `Tasks` and `MemoryTasks`; verify with tests the Monday and Sunday of the week, no day, a time without a day, a week that has ended, the agenda, and moves between day and week
- [x] 5.10 Use them in the tools and the instructions, and compare new tasks with those that share any day; verify with tests a day against a week, a week against a day and the result that the model receives

## 6. Evals and skill

- [x] 6.1 Create `api/evals/` with the 15 cases of the design and the runner; verify with a fake model that a correct result passes, that an unwanted change and a provider error fail, and that the exit code reflects it
- [x] 6.2 Document in `README.md` the command of the evals, its cost, when to run them and that tasks are lost on restart; verify that the check command does not run them
- [x] 6.3 Create `.claude/skills/new-tool/SKILL.md` with the steps for schema, validation, confirmation, tests and eval; verify that following it for `complete_task` matches the code of this change
- [x] 6.4 Record in `docs/decisions.md` the local dates of tasks, the evals as second entry point and the move of `delete_task` to 1.2, and update that phase in `docs/requirements.md`; verify that both documents agree with the specs
- [x] 6.5 Update the evals with the behavior of appointments, errands and tasks without a day; with the real model, verify that all pass three times

## 7. Final check

- [x] 7.1 Run the single check command without `api/.env` and without the variables; verify that it passes without network calls to the provider
- [x] 7.2 Run `openspec validate --all --strict`; verify that it finishes without errors
- [x] 7.3 With the approval of the user for the cost, run the evals; verify that all pass, and write in `design.md` the measured cost and the final `effort`
- [x] 7.4 From `/docs`, send "Mañana tengo dentista a las 10" and then "¿Qué tengo mañana?"; verify that the task appears and that the log shows tools and tokens but not the conversation
- [x] 7.5 Estimate the monthly cost again with the tokens of 7.3 and 7.4; verify that the open problem of `PROGRESS.md` has the new figure

## Workflow follow-up

- Update the memory files, archive this change and commit.
