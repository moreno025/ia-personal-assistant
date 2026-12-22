# Proposal

## Why

The assistant converses but cannot do anything: it has no tools, no tasks and does not know what day it is. Managing tasks by conversation is the center of the product, and proving it in memory first lets the rules settle before the database arrives in 1.2.

## What Changes

- Tasks with title, day, optional time, optional duration and status. A task can also be for any day of a week.
- Four tools for the model: `create_task`, `view_agenda`, `move_task` and `complete_task`. "I have the dentist tomorrow at 10" creates the task.
- The assistant receives the current date, time and time zone, so that it can understand "tomorrow" or "on Friday".
- If the user does not say the day, the task is saved for the current week. An appointment without a time is saved, and the assistant asks for the time. If several tasks match, it asks which one.
- Repeated tasks are not duplicated: the assistant sees the tasks of that day before adding one, and decides whether it is the same thing said in other words.
- First guardrails: validated arguments, a limit of tool calls and model requests per message, and no claim of success when a tool fails.
- If the model fails after something was saved, the error of `POST /chat` says so, to avoid duplicates when trying again.
- Between 10 and 15 evals with the real model, run by hand because they cost money.
- A `new-tool` skill with the steps to add a tool.
- New required variable: `TIME_ZONE`. **BREAKING** for local setup: `api/.env` needs it; the example contains `Europe/Madrid`.

Out of scope:

- `delete_task`: it needs a confirmation, and the assistant does not remember the previous message until 1.2. It moves to that phase.
- Tasks that survive a restart, history, the `times postponed` and `goal` fields (1.2 and stage 2).
- Endpoints for tasks and agenda, and `plan_day` (1.5).
- `change_settings` (1.6), `save_review` (1.8), tasks that repeat every week and warnings about overlapping tasks.

## Capabilities

### New Capabilities

- `tasks`: what a task is and the rules to create, view, move and complete it.
- `assistant-tools`: how the assistant uses tools during a message, with which limits, and what it may claim.
- `assistant-evals`: how the behavior of the real model is checked with example phrases.

### Modified Capabilities

- `chat`: the assistant can now act and knows the date; the reply is the final text after using tools; the cost limit covers several model requests; the log also leaves out tasks.
- `api-configuration`: one more required variable, the time zone.

## Impact

- New code: `api/domain/task.py`; `model.py`, `tasks.py` and `task_tools.py` in `api/application/`; `api/adapters/outbound/memory_tasks.py`; `api/evals/`; and their tests.
- Modified code: `api/application/chat.py`, `api/adapters/outbound/anthropic_model.py`, `api/adapters/inbound/http.py`, `api/config.py`, `api/main.py`, `api/.env.example` and the existing tests.
- New dependency: `tzdata`, the time zone database, which Windows does not include.
- Documentation: `README.md`, `docs/requirements.md` and `docs/decisions.md`. New skill in `.claude/skills/new-tool/`.
- Cost: a message that uses tools needs two or more model requests instead of one. The automated tests still never call the provider.
