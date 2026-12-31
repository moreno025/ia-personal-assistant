# Tasks

The user runs every command that changes a database or signs in to the hosted project.

## 1. Rules of the tasks

- [x] 1.1 Update `docs/requirements.md` (tools `skip_task`, `view_overdue` and `save_plan`, limit of evals, and the question about overdue tasks in RF6 and phase 1.8) and record the decisions of the user in `docs/decisions.md`; verify that they match `proposal.md`
- [x] 1.2 Add the status `skipped`, the reasons of `InvalidTaskError` and whether a task is overdue to `domain/task.py`; verify with tests both sides of each limit, including Sunday and Monday for a week
- [x] 1.3 Add `skip`, `reopen`, `overdue` and `edit` to `Tasks`, and `pending_before` to the port and the memory adapter; verify with tests the scenarios of `specs/tasks/spec.md` that do not depend on the API

## 2. Storage

- [x] 2.1 Write the migration that accepts `skipped` and adds `messages.plan`, with the skill `supabase-migration`; the user applies it to the local database, and the tests of access and of each check pass
- [x] 2.2 Implement `pending_before` in `SupabaseTasks`; verify that the shared tests pass for both adapters and that the tasks of another user do not appear

## 3. Tasks through the API and the assistant

- [x] 3.1 Add `GET /agenda`, `POST /tasks`, `PATCH /tasks/{id}` and `DELETE /tasks/{id}` in `http_tasks.py`; verify their scenarios, each code, the 404 and the 503, and that the test of endpoints without a session includes them
- [x] 3.2 Verify with a test that the log has neither the content nor the identifier of the tasks when these endpoints work or fail
- [x] 3.3 Add the tools `skip_task` and `view_overdue` with the skill `new-tool`; verify their tests, and that `view_agenda` shows skipped tasks as such

## 4. Panel

- [x] 4.1 Extend `forwardToApi` with the method, the codes and the new statuses, share the check of the origin and create the three Route Handlers; verify with a simulated API the known and unknown codes, an identifier that is not a UUID and a request from another site
- [x] 4.2 Write the reducer and the client of `lib/agenda/`; verify with tests the groups, the change of day, late answers, failures and the expired session
- [x] 4.3 Create the list of the day with its arrows, groups and boxes; verify with tests the scenarios of viewing, changing the day and completing
- [x] 4.4 Create the form to add and edit, with the confirmation to delete; verify with tests its scenarios, that the keyboard is enough and that the focus returns where it was
- [x] 4.5 Create the list of overdue tasks with its actions; verify with tests its scenarios
- [x] 4.6 Put the day in `Home`, with the tabs of the phone and the center of the desktop, and load it again when a reply ends or the page becomes visible; verify with tests that the conversation is not interrupted and the open form is kept
- [x] 4.7 Check in the browser, at 390 and 1440 pixels and in both themes, the scenarios of `specs/web-appearance/spec.md` and the contrast of the new pairs of colors
- [x] 4.8 The user reviews the panel with the local database; verify that their corrections are applied

## 5. Plan of the day in the API

- [x] 5.1 Write in `domain/day_plan.py` whether two stretches of time overlap; verify with tests one after the other, partial, one inside the other and the same start
- [x] 5.2 Write the rest of the rules of a plan and the use case that proposes it in `application/day_plan.py`; verify with tests each scenario of hours, durations, tasks that are not allowed and tasks left out
- [x] 5.3 Add `save_all` to the port and both adapters, and the use case that saves a plan; verify the plan that is no longer valid, the later answer, and with the local database that a failure leaves every task unchanged
- [x] 5.4 Store the plan with its reply in the port and both adapters of the history; verify that it is the same after reading it
- [x] 5.5 Add the tools `plan_day` and `save_plan`, the pending plan in the instructions and the plan in `Reply`; verify each scenario of the confirmation, including a new plan and a confirmation in the same message
- [x] 5.6 Add `plan` to `done` and to `GET /messages`; verify that it has no identifiers and that the log does not contain it
- [x] 5.7 Extend the evals with the pending plan, the proposed one and the four new cases, and run them after telling the user the cost; verify that all pass and record the tokens in `design.md`

## 6. Plan in the chat

- [x] 6.1 Add the plan to the events, the messages and the reducer; verify with tests an old plan, the last one and a retried message
- [x] 6.2 Create the card with its buttons; verify with tests the scenarios of `specs/web-chat/spec.md` and the text for the screen reader

## 7. Final check

- [x] 7.1 Run the check command with `--database`, the build and `openspec validate --all --strict`; verify that everything passes
- [x] 7.2 With the local database and the real model: create, edit, complete, skip and delete from the panel; organize a day with an appointment, ask for a change, save it and see it in the panel; verify also a plan confirmed after deleting one of its tasks
- [x] 7.3 The user applies the migration to the hosted database and repeats a short test; verify that the panel and a plan work
- [x] 7.4 Update `README.md` and `docs/structure.md`; verify that every path exists

## Workflow follow-up

- Update the memory files, archive this change and commit.
