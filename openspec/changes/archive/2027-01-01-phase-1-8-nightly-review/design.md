# Design

## Context

- The API has no public address (`vercel.json`, checked by `web/deployment.test.ts`), so nothing outside the web app can call it.
- `MessageHistory.add` only stores pairs of question and reply, and `Chat` takes the confirmations from the last stored message.
- `Tasks.complete` and `Tasks.skip` only change the status. Nothing says when it happened.
- `Preferences`, `Tasks` and `ChatModel` already exist and are connected in `api/main.py`.
- A migration must work with the published version and with the next one (spec `deployment`).

See `proposal.md` for the motivation and `specs/` for the behavior. The user chose on December 31, 2026: 22:30, a review that is saved without waiting for the answer, `closed_at` and `deleted_at` only in `tasks`, and Vercel Schedules with Supabase Cron as the alternative.

Checked in the documentation of Vercel on the same day:

- Schedules is in beta on every plan. On the free one, a cron runs every 15 minutes at most, starts up to 15 minutes late, and there are 5000 runs per month.
- A schedule with an `entrypoint` runs a Python module as a private service. Rewrites cannot reach it. It accepts a time zone and follows its daylight saving time.
- A run that fails is not repeated, and the same run can be delivered more than once.
- `vercel dev` does not run these schedules.
- Not documented: whether `schedules` works next to `services`, whether it receives the variables of the project and which `uv.lock` it uses.

## Goals / Non-Goals

**Goals:**

- The rules of the review do not know who starts it: changing the clock changes one adapter.
- Any run can fail or be repeated without a duplicate or a lost review.

**Non-Goals:**

- Being on time to the minute.
- A general system of scheduled jobs.

## Decisions

### 1. A frequent clock, and the API decides

```text
 Vercel Schedules            api/ (private service)
 */15 18-23, Madrid  ----->  cron.py --> NightlyReview.run()
                                           |
                             is it time? --+--> no: end
                                           |
                                          yes
                                           v
                             review of today saved? -- no --> save it
                                           |
                                           v
                             has tasks and no message? -- yes --> write and store it
```

The clock knows nothing about the settings. Each run asks what is missing today, so the next one repairs a failed one, until 23:45. The rule, in `domain/review.py`, is pure: it receives the current time and the chosen one. A run that is delayed past midnight sees a time earlier than the chosen one and does nothing.

The limit of 23:00 leaves four runs for the last possible time.

Alternative: a schedule at the exact time of the user, changed at runtime. The free plan would still delay it, and the time would be in two places. Alternative: Supabase Cron, exact to the minute, but it needs a public path, a secret in two places and an exception in the test that keeps the API private.

### 2. A second entry point

`api/cron.py` has the function with `@schedule`. It imports the use case from `main.py`, where everything is already connected, and only calls it. The import is inside the function: Vercel imports `cron.py` to build the app, and `main.py` reads the configuration when it is imported, so a missing variable would stop the whole deployment instead of one run. It is the only file that imports `vercel.schedules`, and `test_architecture.py` forbids that package in `application/`.

```json
"schedules": {
  "nightly": { "root": "api/", "entrypoint": "cron", "runtime": "python" }
}
```

The frequency, the time zone, the region `dub1` and the maximum duration are in the decorator, because `vercel.json` does not accept them for a module. The time zone of the clock is fixed there, and only decides from which hour to which hour it asks; the review uses `TIME_ZONE`. A test checks that the schedule covers every allowed time.

Importing `main.py` also creates the HTTP application, which nobody uses there. It takes little, and separating the connections in another file is not worth it yet.

A run that fails ends with an error without private data, so that Vercel shows it as failed.

`web/deployment.test.ts` checks that every schedule has an `entrypoint` and no `path`, which would be public.

To try it on the computer, `python cron.py 22:30` runs the review as if it were that time today. It is rejected unless `APP_ENV` is `development`.

### 3. Prove the clock first

What is not documented could invalidate decisions 1 and 2. Before anything else, a schedule is published that only creates the configuration, reads the settings from the database and logs whether each step worked, without values. If it fails, the work stops, and this change is updated for Supabase Cron with the user. Decisions 1 and 4 to 9 would stay the same.

Result on January 1, 2027: the schedule works next to the two services, in Dublin and with the time zone of Madrid. Started by hand, it receives the variables of the project and reads the settings from the database in 1.5 seconds. A run on its own was not seen before closing the phase: the user accepted it without that proof.

### 4. The review is a photograph

Table `reviews`, with `(user_id, date)` as its key: `created_at`, `done`, `pending` and `overdue` as JSON lists, and `reasons`. Each item has the identifier of the task, its title and its last day.

A photograph is needed because moving a task changes its date: afterwards, `tasks` cannot say that it was left undone that day. What is done after the review is not in it, but `closed_at` keeps it, so the weekly analysis (2.4) must combine both.

The key makes one review per day a rule of the database. Saving ignores a review that already exists and returns the stored one, so two runs at once work with the same photograph.

As with `messages.plan`, the lists have the shape of their class: if it changes, the old ones must still be readable.

### 5. The message is identified by its day

`messages.review_date` is null except in the message of a review, and `(user_id, review_date)` is unique. The review does not need a mark such as "sent": it lacks its message if there is none with its day. There is no moment in which the message is stored and the mark is not.

Two runs at once could both call the model, which costs one extra request, but only one message is stored.

`MessageHistory` receives two methods: one that stores the message of a review, and one that tells whether it exists.

### 6. What the model receives when the user answers

A review has no question. Sending two messages in a row of the assistant, or starting with one, depends on what the provider accepts and hides when it was written. `Chat` sends it as a pair instead:

```text
user:      [Thursday 2026-12-31 22:31] (Nightly review. The user has not written anything.)
assistant: Hoy has hecho 3 de 5...
```

With a review in the middle, the last 20 messages can start with a reply without its question. That reply is left out.

The confirmations need no change: they come from the last stored message, which is now the review and has none.

### 7. The code counts and the model writes

The message is one request without tools, with its own short instructions, the language and tone of the user, and the three lists already calculated, with 10 undone tasks at most and the number of the rest. An unfinished reply is a failure: nothing is stored and the next run tries again.

It also receives the messages of today, so that it does not joke about a hard day. `describe_settings` is divided so that the rules of the corrections are not included.

Alternative: a fixed text. It cannot fail and is free, but it needs four languages and three tones, and would sound the same every night.

Results of the evals on January 1, 2027: the four new cases passed 3 of 3 times each, and then all of them 30 of 30 in one run. That run used 372,771 input tokens (348,607 read from the cache and 23,976 written to it) and 7,027 output tokens, about 0.20 USD with the prices of December 2026. The message of a review used about 620 input tokens and 170 output tokens, less than 0.01 USD.

### 8. Reasons

`save_review_reasons` adds a text to the last review, if it is from today or yesterday. It is one text for the whole review, in the words of the user: asking for each task would be tiring. The docstring and the fixed instructions say that it is only used with what the user tells.

`docs/requirements.md` called this tool `save_review`, but the review is saved by the code.

### 9. Closed and deleted tasks

- `Task.closed_at` is part of the domain: `Tasks` sets it with its clock. `deleted_at` is not: for the application a deleted task does not exist. The port receives the instant in `delete`, and each adapter hides those rows in its reads.
- `updated_at` is discarded: any edit changes it, so it does not say when something was done, and nothing needs it.
- Saving a task does not send `deleted_at`, so an edit that arrives late cannot bring a deleted task back.
- There is no check in the database that links `status` and `closed_at`: the published version would break it when it sets a task back to pending.
- The API keeps its permission to delete rows of `tasks` until a later migration, because the published version uses it.

### 10. The time is one more setting

`settings.review_time`, with 22:30 by default in the database, so that the published version can keep saving rows. The range and the quarters are rules of `domain/settings.py`. `GET` and `PATCH /settings` use `HH:MM`, and the panel has a list with the 21 values.

### 11. Showing the review

`GET /messages` adds `review` to each message. In the web app:

- The conversation is read again when the page becomes visible, as the agenda already does. A new event replaces the messages only if no reply is in progress and none has failed; the draft is not touched.
- `Conversation` tells `Home` when the last message is a review that it had not told yet. `Home` opens the chat, or its tab on the phone, without moving the focus.

## Risks / Trade-offs

- [Schedules is in beta and could change] → Only `cron.py`, `vercel.json` and its test know it. The review can be started in another way without touching its rules.
- [The review stops running and nobody notices] → The user would miss the message at night. The dashboard of Vercel shows failed runs. A warning of its own is not worth it before the notifications.
- [The model is down from 22:30 to midnight] → The review is saved without a message, and its tasks are overdue in the next one.
- [Tasks completed before the migration have no `closed_at`] → On the first night, a task completed that day with the previous version is missing from the list. It happens once.
- [The published version does not know `deleted_at`] → If the app goes back to it, the deleted tasks appear again. Nothing is lost.
- ["Delete" no longer removes the text of a task from the database] → Only the user can enter it, and the row can be deleted by hand. The future `memories` must really delete.
- [The model forgets a task in the message] → An eval checks it, and the panel still shows the overdue ones.
- [Twenty-four runs every night, almost all with nothing to do] → Each one makes one or two small requests to the database.

## Migration Plan

1. Pull request with the minimal schedule. The user merges it and checks its runs with `vercel schedules`.
2. The user applies the migration to the local database and, when everything works, to the hosted one. It only adds columns and a table, so the published version keeps working.
3. Second pull request with the rest. The user merges it.
4. Going back: the previous version of Vercel is published again. Its schedule is the minimal one, so there are no reviews, and the database is not touched.
