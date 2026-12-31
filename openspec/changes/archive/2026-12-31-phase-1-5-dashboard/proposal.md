# Proposal

## Why

Tasks can only be seen and corrected by asking the assistant, and those whose day has passed are forgotten. Phase 1.5 gives the day its own place in the app, and lets the assistant propose a schedule that is only saved when the user confirms it.

## What Changes

- New panel in the web app that shows one day: tasks with a time, tasks without one and those of the week, with arrows to change the day. On the desktop it is in the center, with the landscape; on the phone it is the new tab "Hoy", next to "Chat".
- The panel lists the overdue tasks apart: pending tasks whose day or week has passed. Each one can be completed, moved, skipped or deleted.
- From the panel, the user creates, edits, completes and deletes tasks. A completed or skipped task can be set back to pending.
- New status "skipped": the task was not done and will not be, but it is kept, unlike a deleted one.
- New endpoints in the API: `GET /agenda`, `POST /tasks`, `PATCH /tasks/{id}` and `DELETE /tasks/{id}`.
- The assistant can plan a day. It gives a time only to tasks that have none, between 9:00 and 21:00 unless the user says otherwise. The proposal appears as a card in the chat with "Guardar plan" and "Descartar", and what is saved is exactly what was shown.
- New tools of the assistant: `plan_day`, `save_plan`, `skip_task` and `view_overdue`. The last three are not in the table of `docs/requirements.md`, which is updated.
- The evals can be up to 20 instead of 15, to cover the new tools without removing the current ones.

Out of scope:

- The question of the assistant at the end of the day about what is overdue (move, skip or delete). It is part of the nightly review (1.8), which needs the cron and later the notifications (1.9). This phase leaves ready the list and the actions that it will use, and records the decision in `docs/requirements.md`.
- Moving tasks that already have a time, or creating new ones such as breaks, when planning a day.
- The usual schedule of the user and the calculation of free hours (2.1). The hours of the plan cannot be configured yet, only said in the conversation.
- Editing the proposed plan on screen: changes are requested in the chat.
- Week or month views, drag and drop, repeated tasks, search and Google Calendar.
- Garden, More and other sections, and a more detailed illustration.

## Capabilities

### New Capabilities

- `web-agenda`: how the user sees and corrects the tasks in the browser, including the overdue ones.
- `day-plan`: how a schedule for a day is proposed, which rules it meets and how it is confirmed before saving.

### Modified Capabilities

- `tasks`: status "skipped", editing, setting back to pending, overdue tasks and access through the API.
- `assistant-tools`: the assistant can skip a task and view the overdue ones.
- `chat`: the end of a reply includes the plan that it proposes.
- `chat-history`: the stored conversation includes the proposed plans.
- `web-chat`: the plan is shown as a card with its two buttons.
- `web-appearance`: tabs on the phone and the day in the center of the desktop.
- `assistant-evals`: up to 20 evals, which can also check the proposed plan.

## Impact

- API: `domain/`, use cases and tools of the tasks, chat, history, HTTP adapter, both task and history adapters, evals and tests.
- Web app: new panel, its routes to the API, the home layout and the conversation.
- Database: one migration that accepts the new status and adds a column to `messages`. It does not change existing data.
- No new dependencies, environment variables or paid services. Each planned day uses the model in at least two messages: the request and the confirmation.
- Documentation: `README.md`, `docs/requirements.md`, `docs/decisions.md` and `docs/structure.md`.
