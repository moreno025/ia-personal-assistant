# Personal AI assistant: requirements and plan

December 22, 2026

> English version of the original plan. The repository is public, so everything in it is written in English. Changes to the original plan are recorded in [decisions.md](decisions.md).

## How to use this document

You are an expert coding agent and you are going to build a personal AI assistant and companion for a single user. Work in phases, in the order of this document, and do not start one without meeting the criteria of the previous one. Anything marked as "to be decided" is asked, not invented.

## Memory between conversations

Each small phase is done in one conversation. The project state lives in repository files, not in the chat history, so that a new conversation can start without losing anything.

| File | Content |
| --- | --- |
| `docs/requirements.md` | This document |
| `PROGRESS.md` | Current phase, active OpenSpec change, open problems and next step |
| `docs/decisions.md` | Project-wide decisions; those of a single change go in its `design.md` |

- At the start, read `PROGRESS.md` and only what is needed from the others.
- When closing the phase, update these files and `README.md`, and make a commit.
- If the phase will not fit in the conversation, stop, save the state and split what is left.
- **Repository map:** keep `docs/structure.md` with one line per important folder and file, and update it when closing each phase.
- Keep `AGENTS.md`, the instructions file, short, and point it to these files.

## Spec-driven development (OpenSpec)

Tasks are managed with [OpenSpec](https://github.com/Fission-AI/OpenSpec): first we agree on what will be built, then we code it. It requires Node 20.19 or later and is installed in phase 0.1 with `npm install -g @fission-ai/openspec@latest` and `openspec init`.

**One row of the phases is one OpenSpec change:**

1. `/opsx:explore` (optional): think about the problem and the options.
2. `/opsx:propose <name>`: generates the proposal, the specs, the design and the tasks.
3. The user reviews and approves.
4. `/opsx:apply`: the tasks are coded.
5. `/opsx:archive`: once everything is checked, the specs move to `openspec/specs/`.

- `openspec/specs/` describes how the system behaves today; `openspec/changes/` holds what is in progress.
- `openspec/config.yaml` has a short context: stack, hexagonal architecture and this document as a reference.
- The tasks of each phase live in its `tasks.md`, not in `PROGRESS.md`.
- A change can be proposed in one conversation and applied in another, because everything is stored in files.

## Vision

A companion with its own personality and character that keeps the day in order, helps to meet goals and motivates with honesty. It is used as an installable app (PWA) on mobile and desktop, without depending on the PC being on. Later it will listen, speak and also live in a smartwatch or keychain.

## Private app for a single user

The app is for personal use and is not open to the public. This applies from stage 1:

- No sign-up: user registration is disabled in Supabase and the only account is created by hand.
- The API only accepts the authorized `user_id`, even if another user's token is valid.
- Without a session, only the login screen is visible, with no data.
- Search engines do not index it (`noindex`).
- It is not published in app stores and the link is not shared.

**What is published:** only the web app has a public address. The API has none: the web app reaches it through a private connection of the hosting. The nightly review (1.8) is started by Vercel Schedules, which runs a private service, so it needs no public path. The watch (4) will need one of its own, open only for it and protected with its own secret.

**One login:** the login of the app is the only barrier in the main address, so the account needs a long password that is not used anywhere else. The addresses of each single version stay behind the login of Vercel.

## Functional requirements

| ID | Requirement | Stage |
| --- | --- | --- |
| RF1 | Text chat with streaming responses and persistent history | 1 |
| RF2 | Create, move, complete and query tasks and agenda by conversation and from the dashboard | 1 |
| RF3 | Organize the day: the assistant proposes and the user confirms before saving | 1 |
| RF4 | Change the language of the assistant on request: Spanish, English, French or Italian; practice mode with a level from A1 to C2 for each language, with 1 or 2 corrections per message at most | 1 |
| RF20 | Interface in Spanish or English, chosen by the user separately from the language in which the assistant replies | 1 |
| RF5 | Level of casualness when speaking (formal, buddy, unfiltered), adjustable in the dashboard and by conversation | 1 |
| RF6 | Nightly review at the chosen time, with a push notification: done, not done, optional reason, and whether each overdue task is moved, skipped or deleted | 1 |
| RF7 | Goals: ask for deadline, current level, purpose and available hours; say whether they fit in the schedule and give alternatives if not | 2 |
| RF8 | Replan every week according to what was completed and point out tasks that are repeatedly postponed | 2 |
| RF9 | Voice: press to talk and audio response | 3 |
| RF10 | Animated character with idle, listening, thinking and speaking states | 3 |
| RF11 | Client on an ESP32-S3 smartwatch or keychain, with the same memory and tools | 4 |
| RF12 | Search everything the user has given the assistant before replying (RAG), and say so when it finds nothing | After stage 2 |
| RF13 | Know the user: remember tastes, concerns and things they want to do. The user can see, correct and delete what is remembered | 1 |
| RF14 | Phrase of the day: the user writes down phrases in the app, which shows one each day at random, without using the model | 1 |
| RF15 | Goals also cover projects, trips, the year and the bucket list. Each one keeps why it matters, in the user's words, and the assistant recalls it when the user slows down | 2 |
| RF16 | Habits, routines, challenges, workouts and meals. Completed habits make the cherry tree bloom; a missed day never withers it | 2 |
| RF17 | Notes and journal, with a question from the assistant | After stage 2 |
| RF18 | Library and learning: books read, and recommendations based on them and on the user's interests | After stage 2 |
| RF19 | More seasonal themes (cherry blossom and maple) and a more detailed illustration, with small animations | Without a phase yet |

## Non-functional requirements

- **Honesty:** it encourages, but says tactfully when something is being postponed or a plan is not realistic. The level of casualness changes the tone, never the honesty.
- **Calculations in code:** free hours and dates are calculated by Python, not by the model.
- **Security:** a single authorized user, token validated on every endpoint, RLS on every table and keys only on the server.
- **Time zone:** `Europe/Madrid` by default and configurable; instants stored in UTC, and the date and time of tasks as in the user's calendar.
- **Interface language:** Spanish by default, and English from phase 1.6.
- **Cost:** free plans at first; record tokens per request and set a spending limit with the model provider.
- **Portability:** the assistant logic does not depend on Vercel or the web, so that it can move to a Raspberry Pi.
- **Mobile first:** installable PWA. On iPhone, push notifications require adding it to the home screen.
- **New versions:** an open app says that there is a newer version and offers to update. It never reloads on its own.

## Architecture and stack

*Diagram: all clients use the same assistant.*

- Next.js PWA (mobile and desktop) ↔ FastAPI API: from the server of Next.js, through a private connection
- Watch or keychain (stage 4) → FastAPI API, through a public path of its own
- FastAPI API (domain, use cases and adapters) ↔ AI model, through its API
- FastAPI API ↔ Supabase (data and Auth): data
- Vercel Schedules → `api/cron.py`: a private service, without an address, that uses the same use cases as the API
- The schedule starts the review, and the API sends the push notification to the PWA.

Stack:

- **Frontend:** Next.js with TypeScript, PWA.
- **Backend:** Python with FastAPI, our own, with hexagonal architecture. Supabase provides the database and the login, not the logic.
- **Data:** Supabase (Postgres, Auth, RLS).
- **Model:** Claude Sonnet 5.6 (`claude-sonnet-5-6`), behind our own interface and configurable by environment variable.
- **Push:** Web Push with VAPID keys.
- **Deployment:** Vercel, which also starts the scheduled work (Vercel Schedules). Functions have a limited duration; do not assume permanent processes or write to disk.

```text
ia-personal-assistant/
├── web/                # Next.js (PWA)
├── api/
│   ├── domain/         # entities and rules: tasks, goals, free slots
│   ├── application/    # use cases and ports (interfaces)
│   ├── adapters/
│   │   ├── inbound/    # FastAPI
│   │   └── outbound/   # Supabase, model, push, voice
│   ├── tests/
│   ├── cron.py         # entry point of the scheduled work
│   └── main.py         # connects ports and adapters
└── supabase/
    └── migrations/
```

**Hexagonal architecture rules**

- Dependencies point inwards: `domain/` does not import FastAPI, Supabase or the model SDK.
- Ports only for what may change: data, model, notifications and voice. Do not create interfaces out of habit.
- Use cases are tested with in-memory adapters.
- Authentication is Supabase's; we do not implement our own.

## Initial data model

| Table | Main fields |
| --- | --- |
| `settings` | language, practice mode, level of each language, casualness, time of the nightly review. The time zone stays in the configuration of the API |
| `messages` | role, content, date, tokens, day that it reviews, whether it asks to remember something delicate |
| `memories` | kind (taste, concern, wish or another fact), text, reason in the user's words, when it was created and corrected |
| `phrases` | text, author and work, the same three in English if there is that version, last day that it was shown |
| `tasks` | title, date, whole week or not, time, duration, status, times postponed, when it was closed, when it was deleted, goal |
| `base_schedule` | day of the week, start, end, type |
| `goals` | measurable target, deadline, hours per week, milestones, status |
| `reviews` | date, done, pending, overdue, reasons |
| `push_subscriptions` | endpoint, keys, language of the interface, last review that was notified |

All of them have `id`, `user_id` and `created_at`, except `settings`, which has one row per user, identified by `user_id`, and `reviews`, which has one per day, identified by `user_id` and `date`. Deleting a task hides it and keeps its row; only tasks work this way. A memory, a phrase, and a device that no longer receives notifications, are really deleted.

## Assistant tools

| Tool | What it does | Confirmation |
| --- | --- | --- |
| `view_agenda` | Reads tasks and commitments in a date range | No |
| `create_task` | Creates a task | No, if the user dictates it |
| `move_task` | Changes date or time | Yes, if it is the assistant's idea |
| `complete_task` | Marks as done | No |
| `skip_task` | Marks as skipped: it was not done and will not be, but it is kept | No |
| `view_overdue` | Reads the pending tasks whose day or week has passed | No |
| `delete_task` | Deletes a task | Yes |
| `plan_day` | Proposes a schedule for the day, without saving it | No |
| `save_plan` | Saves the schedule that was proposed | Yes |
| `change_settings` | Language, practice mode, level, casualness and time of the nightly review | No |
| `save_review_reasons` | Adds to the last review why something was not done, if the user tells it. The review itself is saved by the code | No |
| `view_memories` | Reads everything remembered about the user: for ideas or advice, if they ask for it, and before changing it | No |
| `save_memory` | Remembers something about the user, or corrects what was remembered. The reply always says so | Only for health, money or other people |
| `delete_memory` | Really deletes something remembered. The chat does not change | Yes |
| `calculate_free_slots` | Calculates free hours in code (stage 2) | No |
| `create_goal` | Saves goal, milestones and sessions (stage 2) | Yes |
| `replan` | Adjusts the plan according to what was completed (stage 2) | Yes |

Each tool validates its arguments with Pydantic and returns a result or a clear error. The assistant never claims to have done something if the tool failed.

## Initial API

| Method and path | Use |
| --- | --- |
| `POST /chat` | Message and streaming response |
| `GET /agenda` | Tasks and commitments by range |
| `POST /tasks`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}` | Management from the dashboard |
| `GET /settings`, `PATCH /settings` | Preferences |
| `GET /memories`, `PATCH /memories/{id}`, `DELETE /memories/{id}` | Seeing, correcting and deleting what is remembered |
| `GET /phrases`, `POST /phrases`, `PATCH /phrases/{id}`, `DELETE /phrases/{id}` | Seeing, adding, correcting and deleting the phrases |
| `GET /phrases/today` | Phrase of the day, which is chosen with the first request |
| `GET /push/key` | Public key that a device needs to turn the notifications on |
| `POST /push/subscribe`, `POST /push/unsubscribe` | Registering and removing a device |
| `POST /push/test` | Test notification for one device |

## Phases and acceptance criteria

Each row is one conversation. It is closed when its criterion is met.

### Stage 0: foundation

| Phase | What is done | Finished when |
| --- | --- | --- |
| 0.1 | Architecture, repository and memory files | The user approves the structure and there is a first commit |
| 0.2 | Minimal FastAPI and environment variables | An endpoint responds locally; there is a `.env.example` and `.env` is ignored |
| 0.3 | `POST /chat` with the model | It responds from the interactive documentation |

### Stage 1: first usable version

| Phase | What is done | Finished when |
| --- | --- | --- |
| 1.1 | Task tools, in memory and with tests | "I have the dentist tomorrow at 10" creates the task |
| 1.2 | Supabase: tables, migrations and RLS; history and `delete_task` with confirmation | History and tasks survive a restart |
| 1.3 | Login and single-user access | Without a valid session, endpoints return 401 or 403 |
| 1.4 | Chat in Next.js with streaming | It is possible to converse from the browser |
| 1.5 | Tasks and agenda dashboard, and `plan_day` | Tasks can be seen and edited; the plan is confirmed before saving |
| 1.6 | Language of the assistant and of the interface, practice mode and casualness | They change on request and are kept; the interface can be used in English |
| 1.7 | Deployment, PWA and notice of a new version | It installs on the phone, works with the PC off and is private |
| 1.8 | Nightly review, with its time in `settings`, which asks what to do with the undone and overdue tasks: move, skip or delete | The review is saved after the chosen time, 15 minutes late at most, with every device off |
| 1.9 | Push notifications when the nightly review is ready, turned on in each device. Out: notifications about anything else, answering from them, and a list of the devices | The notification reaches the iPhone with the app closed |
| 1.10 | Coding agent harness: secrets, database, migrations and common instructions | A commit with a secret, a database command of the agent and a migration that deletes data without a reason are rejected |
| 1.11 | Memory of the user (RF13): tastes, concerns and things they want to do, with their reason. Out: RAG, and writing on its own initiative | Something told in one conversation is announced, remembered in a later one, and can be seen, corrected and really deleted |
| 1.12 | Phrase of the day (RF14), with a tab to manage the phrases. Out: using the model, notifications, and adding several at once | The app shows each day one of the phrases of the user, the same in every device |

### Stage 2: goals and analysis

| Phase | What is done | Finished when |
| --- | --- | --- |
| 2.1 | Base schedule and `calculate_free_slots` | Free hours pass the tests |
| 2.2 | Goals and feasibility | It asks for deadline, level, purpose and hours; if it does not fit, it gives alternatives |
| 2.3 | Weekly replanning | It adjusts the plan and points out what is postponed |
| 2.4 | Weekly analysis | It meets the criteria of its section |
| 2.5 | Habits and cherry tree | A habit completed by conversation or in the app makes the tree bloom |

The requirements marked as "after" a stage are split into phases when that stage is finished.

### Stage 3: voice and character

| Phase | What is done | Finished when |
| --- | --- | --- |
| 3.1 | Speech to text | A message can be dictated |
| 3.2 | Text to speech | It responds in audio in the active language |
| 3.3 | Character design | Name and appearance approved |
| 3.4 | Animation with Rive or another option | It reflects idle, listening, thinking and speaking |

### Stage 4: hardware

| Phase | What is done | Finished when |
| --- | --- | --- |
| 4.1 | Choose a board and install [XiaoZhi](https://github.com/78/xiaozhi-esp32) or other firmware | The board boots, with microphone and screen |
| 4.2 | Connect the board to this API | It converses with the same assistant |
| 4.3 | Secure device access | It has its own revocable token |

## Weekly analysis (stage 2)

Once a week, the assistant acts as a habit coach based on tasks and reviews. It is not a psychologist: it does not diagnose or label personalities.

**Content of the analysis**

- Completion, postponed tasks, the hours when most is completed and overplanning.
- Observations with the data that supports them, followed by a question before interpreting.
- What went well.
- A single improvement to try the following week, which is reviewed afterwards.

**Rules**

- Metrics are calculated by code; the model only comments on them.
- It talks about what the user does, not what they are like.
- If there is little data, it says so and does not invent patterns.
- The user can correct the observations and delete what is remembered about them.
- If the user says they are having a hard time, it drops the jokes, listens and encourages them to talk to someone they trust or a professional.

**Data:** `analyses` table with week, metrics, observations, proposed improvement, user response, `user_id` and `created_at`, protected with RLS.

**Acceptance criteria**

- [ ] Every figure in the analysis matches the saved tasks and reviews
- [ ] With insufficient data it does not present any pattern
- [ ] The user can correct and delete an analysis

## Working rules for the agent

1. Before each phase, create the proposal with `/opsx:propose` and wait for approval before `/opsx:apply`.
2. Deliver small changes that can be run and tested.
3. Write tests for `domain/` and `application/`, especially for dates, time zones and free slots. In tests, simulate the model.
4. Use types in Python and TypeScript.
5. Change the schema only with migrations.
6. Check the current documentation of each library before using it.
7. Do not push keys to the repository or expose them in the frontend.
8. Ask for confirmation before deploying, deleting data or adding paid services.
9. Update `README.md` when closing each phase: how to start, variables and decisions made.
10. Do not add features outside this document; propose them separately.

The project is built in Python. The way of storing the state is described at the beginning of the document and applies to every phase.

## Coding agent harness

It is set up in phase 0.1 and grows with the project.

- Short common instructions in `AGENTS.md`, which `CLAUDE.md` imports, pointing to `PROGRESS.md` and this document.
- A single command that runs format, types and tests (`ruff`, `mypy` or `pyright`, `pytest`, and the lint and types of `web/`). No phase is closed if it fails.
- Permissions: do not read `.env` or reach a database; do not deploy, delete data or add paid services without confirmation. From phase 1.10, a guard checks them before each tool.
- From phase 1.10, each commit and the whole history are checked for secrets, and a migration that deletes data needs a written reason.
- One commit when closing each phase and the same checks in GitHub Actions.

## Assistant guardrails

They apply from phase 1.1.

- Validated arguments for each tool, and confirmation for what cannot be undone.
- Maximum number of tool calls per message.
- Spending limit with the model provider.
- External emails, websites and events are treated as data, never as instructions.
- Between 10 and 40 evals with example phrases and expected results, run when the prompt or the model changes.

Multi-agent setups, observability platforms and complex moderation filters are out of scope for now.

## Project skills

Each skill is a folder with a `SKILL.md` (name, when to use it and steps); in Claude Code they go in `.claude/skills/`. They are created when the task appears, not all at the beginning.

| Skill | Purpose | Phase |
| --- | --- | --- |
| `new-tool` | Schema, validation, confirmation, tests and eval of a tool | 1.1 |
| `supabase-migration` | Create a migration with RLS and test it | 1.2 |

It is also worth reviewing published skills before using them: the Supabase ones (`npx skills add supabase/agent-skills`) and, for the interface, Anthropic's `frontend-design`.

## Open decisions

- [x] UX and UI of the app: screens, navigation and look. See [decisions.md](decisions.md)
- [ ] Character name
- [ ] Appearance and animation style
- [ ] Base personality
- [x] Final model provider: Anthropic, with Claude Sonnet 5.6
- [x] Monthly spending limit for the model: 10 EUR
- [ ] Where the user's agenda is today and whether it syncs with Google Calendar
- [ ] Whether the assistant writes on its own initiative besides the review
- [ ] RAG (RF12): reviewed when stage 2 is finished. Whether there will be files or large amounts of data, whether `messages` and `memories` are enough without it, its phase and the embeddings provider, within the monthly limit
- [x] Languages to practice: English first, and French and Italian later. The user tells the assistant the level of each one
- [ ] Speech-to-text and text-to-speech providers (stage 3)
- [ ] Board model (stage 4)

**Character: decided in phase 3.3.** Name, appearance, voice and personality are left for then. Until that moment a provisional avatar is used, and those four elements are configurable, not hard-coded. The design and the voice will be original.
