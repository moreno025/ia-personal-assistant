# Design

## Context

`Tasks` (`api/application/tasks.py`) already creates, moves, completes and deletes with its rules, and only the tools of the assistant use it. The API has `POST /chat` and `GET /messages`. The web app has one screen, `Home`, with the landscape and the conversation; its server calls the API with the token and never sends the reason of an error to the page.

A deletion is already confirmed in code: the reply stores what it asked to delete in `messages.deletion_requests`, and only the next message can confirm it. See `proposal.md` for the motivation and `specs/` for the behavior.

The user chose on December 31, 2026: a day with arrows, a form to edit, a plan that only gives a time to tasks without one, 9:00 to 21:00 by default, a card with buttons to confirm, and a list of overdue tasks that can be moved, skipped or deleted.

## Goals / Non-Goals

**Goals:**

- One set of rules for the assistant and the panel, in `domain/` and `application/`.
- The plan that is saved is the one that the user saw, whatever the model does.
- The nightly review (1.8) can reuse the overdue tasks and their actions without changing them.

**Non-Goals:**

- Finding the best schedule by code. The model chooses the times and the code checks them.
- Live synchronization between devices. The last change wins.
- A library for the state of the page, dates or forms.

## Decisions

### 1. Skipped is a status

`TaskStatus` gets `SKIPPED`. A skipped task stays in its day, so the weekly analysis (2.4) can tell what was not done.

Alternatives: deleting it loses that information; a separate date or flag allows combinations without meaning, such as done and skipped.

`complete` also accepts a skipped task, because the user can end up doing it. `skip` rejects a done one: undoing that needs `reopen`, which is explicit.

### 2. Overdue is calculated, not stored

A task is overdue if it is pending and its last day is before today. Storing it would need a process at midnight. The port gets `pending_before(day)`: for a day it compares the date; for a week, its Monday with the Monday of the current week. The existing index covers it.

### 3. `edit` next to `move`

`Tasks.edit` receives the changes to apply, where "not given" is different from "remove". `move` stays as it is, because the model works better with a small tool, and `null` already means "keep" there.

Both share the private function that builds the moved task, rejects the past and counts the postponement. `edit` only rejects the past when the day changes: otherwise the title of an overdue task could not be corrected.

### 4. Reasons as codes

`InvalidTaskError` gets a `reason` from an enumeration, besides its message. The message is in English and written for the model; the page needs its own text in Spanish, and in English from 1.6. The HTTP adapter turns the reason into `{"detail": {"code": "past_date"}}`.

The web app only passes to the page the codes that it knows. The rest is "not available", as now. The 422 of a request with a wrong shape has no code: the form prevents it.

### 5. Endpoints

| Endpoint | Detail |
| --- | --- |
| `GET /agenda?start&end` | Returns `today`, `tasks` and `overdue` in one response, so the page never mixes two moments or uses the date of the device |
| `POST /tasks` | Title, date, whole week, time and duration |
| `PATCH /tasks/{id}` | Either `status` or content. Pydantic tells which fields were sent |
| `DELETE /tasks/{id}` | Without a second confirmation: the user confirms it in the page. The confirmation of the chat exists because the model can misunderstand |

They go in the private router, so the test that calls every endpoint without a session already covers them. `create_app` receives `Tasks` as one more argument.

`http.py` would have too many different things, so the endpoints of the tasks go in `adapters/inbound/http_tasks.py`, which returns a router.

### 6. Calls from the page

Route Handlers `app/api/agenda`, `app/api/tasks` and `app/api/tasks/[id]` use `forwardToApi`, which learns the method and to pass the codes and the statuses 201, 204 and 404. The checks of the origin move from the chat to a shared function used by every handler that changes something. The identifier must be a UUID before building the address, so that it cannot point to another endpoint.

Alternative: Server Actions. They run one after another and refresh the page, and the chat and the messages already use handlers.

### 7. State of the panel

`lib/agenda/` follows `lib/chat/`: a reducer that decides, a client that calls the network, and components that draw. The page has no optimistic changes: a task shows the new status when the API confirms it, and its box is disabled until then. The response of a change is not used to update the lists; the agenda is loaded again, because one change can move a task between groups.

- The chosen day is `null` for today, so the panel follows the change of day alone.
- Each load has a number, and only the answer of the last one is used.
- `Conversation` tells `Home` when a reply ends, well or badly, and the panel loads again. Knowing whether the reply changed something would need more in the stream, and a load has no cost of model.
- It also loads when the page becomes visible.
- The form has its own state, which a load does not touch.

### 8. Layout

`Home` keeps the conversation and the panel always mounted, and CSS shows one, the other or both. On the phone, the tabs are buttons in a `nav` with `aria-current`. The chosen tab is not in the address: there is one page, and 1.7 decides what the installed app opens.

On the desktop, the greeting stays above and the day is a card over the landscape, with its own scroll. The tree and the koi stay visible at its side.

The form is a `<dialog>`, which already manages the focus, the Escape key and the background. The confirmation to delete is inside it, and in the row of an overdue task.

### 9. The model proposes and the code checks

`plan_day` receives the day, the hours (null for the default ones) and a list of task, time and duration (null if the task has one). `application/day_plan.py` loads the tasks of that day and returns a `DayPlan` or an error with every problem found, so that the model corrects all of them at once. The rules without storage, such as overlapping, go in `domain/day_plan.py`.

The successful result includes the tasks without time that were left out. If the model forgot one, or it does not fit, it knows and has to say so.

Alternative: the code places the tasks. It would be exact, but it cannot tell that the gym is better in the afternoon or that a call needs office hours, and "the gym later" would need its own logic. The code still guarantees what must not fail.

An appointment without duration takes one hour. Ignoring it would allow a task in the middle of the dentist; asking every time would make planning tiresome.

- The plan of today starts at the current time, and that is the hour that the card shows.
- The plan includes the tasks with a time that touch its hours. They are never a reason to reject it by themselves, even if two of them overlap.

### 10. The plan is stored with the reply

`messages` gets a nullable column `plan jsonb` with the snapshot that the user saw: day, hours and entries with identifier, title, time, duration and whether it is fixed or its duration is proposed. The API removes the identifiers when it sends it.

Alternatives: a table of plans needs its own life cycle, and a plan only lives until the next message; keeping it in memory does not survive a restart or work on Vercel; reading it again from the text of the reply would make the model write it twice.

`save_plan` has no arguments: it applies the plan of the previous reply. If a new plan was proposed while answering this message, `save_plan` is rejected, because the user has not seen that one and the previous one is no longer what they want. An attempt that breaks the rules counts too: the user asked for a change.

When saving, the rules are checked again with the current tasks, except the current time: the user can take a few minutes to answer. The hours of the snapshot are used, and the day must not have passed. If a task has received another duration since then, the plan is not valid either.

The port gets `save_all`, which writes the tasks in one request. PostgREST runs each request in one transaction, so all are saved or none.

The instructions of the next message include the pending plan, as they already do with a deletion, in the part that is not cached.

### 11. The card and its buttons

The card belongs to the message, so it stays in the history without buttons. "Guardar plan" sends "Sí, guarda el plan" and "Descartar" sends "No, descarta el plan", as the buttons of a deletion do. The model is told not to repeat the schedule in its text.

Alternative: an endpoint that saves the plan without the model. It is faster and saves about one cent per plan, but adds a second way to confirm, and the conversation would not show what happened. The four fixed messages name their action, so a deletion and a plan in the same reply are not confused.

### 12. Tools and module

`TaskTools` is generalized with the least change: `ToolContext` gets the planner and the pending plan. The plan tools go in `application/plan_tools.py`, and `TOOLS` joins both modules. What both share goes in `application/tool_base.py`, because each one importing the other would be a circular import. The skill `new-tool` is updated if its steps change.

Nine tools instead of five make the cached part longer. Its cost is measured with the evals.

### 13. Evals

New cases: organize a day with an appointment, confirm the plan, ask for a change in it, and skip an overdue task. The limit goes from 15 to 20: removing cases that found real mistakes to respect a number would be worse, and all of them cost about 0.10 USD per run.

Results on December 31, 2026: the four new cases passed 3 of 3 times each, and then all of them 19 of 19 in one run. That run used 193,814 input tokens (181,838 read from the cache and 11,846 written to it) and 4,602 output tokens, about 0.11 USD with the prices of December 2026. Every plan was valid at the first attempt.

## Risks / Trade-offs

- [The model does not find a valid plan in its 6 requests] → the error lists every problem at once. The evals measure it.
- [A plan is confirmed twice, or after a lost connection] → the second time, its tasks already have a time and nothing is saved.
- [Creating a task is repeated after a lost connection] → the rule against identical tasks rejects it and the form says that it already exists.
- [The text of the form is lost if the session expires] → accepted: it is short, and the draft of the chat is still kept.
- [Two devices edit the same task] → the last one wins; the panel loads again when the user returns to it.
- [The phase is long] → the panel (groups 1 to 4) works without the plan (groups 5 and 6), so work can stop between them with everything passing.

## Migration Plan

1. One migration: the check of `tasks.status` accepts `skipped`, and `messages` gets `plan`. The user applies it to the local database first.
2. The hosted database receives it at the end, before using the new code with it. The current code keeps working with the new structure.

To go back, revert the code. The column can stay; tasks already skipped would have to be changed to another status, because the previous code does not know it.
