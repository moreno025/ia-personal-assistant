# Proposal

## Why

Nobody brings up what was left undone if the user does not open the panel, and nothing records how each day went. Phase 1.8 adds a nightly review: at the chosen time the app saves what was done and what was not, and the assistant asks what to do with the rest.

## What Changes

- At 22:30 by default, the review of the day is saved on its own, whether or not the user answers. It keeps what was done that day, what was left undone and what was overdue.
- The assistant leaves a message in the conversation, in the language and tone of the user, that asks whether to move, skip or delete what is not done. Until notifications arrive (1.9), the user finds it when opening the app, which shows the chat.
- The user answers freely. The existing tools move, skip and delete tasks, and deleting still needs a confirmation. If the user tells why something was not done, the reason is saved in the review; the assistant asks once and does not insist.
- A day with nothing done, undone or overdue is saved without a message.
- The time is changed in the settings panel or by talking, in quarters of an hour from 18:00 to 23:00.
- Tasks remember when they were completed or skipped (`closed_at`).
- A deleted task disappears from the app but is kept in the database with the moment of its deletion (`deleted_at`), for future statistics. Only tasks work this way.
- The clock is Vercel Schedules, which runs a private service, instead of the Supabase Cron that `docs/requirements.md` planned. The API still has no public address and there is no new secret. A review can start up to 15 minutes late.
- There can be up to 30 evals instead of 26.

The first step is to publish a minimal schedule, because the documentation does not confirm that it works next to our two services or that it receives their variables. If it does not, the alternative is Supabase Cron with a public path and its own secret, and this change is updated before going on.

Out of scope:

- Push notifications (1.9).
- Statistics, the weekly analysis (2.4) and replanning (2.3).
- Restoring a deleted task, an `updated_at` column and soft deletion in other tables.
- Turning the review off, a card with one button per task and a screen with past reviews.
- Reviewing a past day that was missed because of a long failure.

## Capabilities

### New Capabilities

- `nightly-review`: when the day is reviewed, what is saved, what the assistant asks and what is done with the answer.

### Modified Capabilities

- `tasks`: they keep when they stopped being pending, and a deleted one is hidden instead of removed.
- `assistant-settings`: the time of the review is one more setting.
- `chat-history`: a message of the assistant can be stored without a question, and the conversation tells which messages are reviews.
- `assistant-tools`: a tool saves the reasons of the user, and `change_settings` changes the time.
- `web-chat`: the message of the review appears when opening the app or returning to it.
- `web-settings`: the panel includes the time of the review.
- `deployment`: work can be scheduled without a public address.
- `assistant-evals`: the limit is 30 and the message of the review can be judged.

## Impact

- Database: a table `reviews`, two columns in `tasks`, one in `settings` and one in `messages`. The published version keeps working with them.
- API: new domain and use case of the review, its storage, a tool, and a second entry point for the schedule. New dependency: `vercel-schedules`, only used by that entry point.
- Web app: settings panel, state of the conversation and home.
- `vercel.json` and its test.
- Vercel Schedules is in beta and free within the limits of the plan: about 740 of 5000 runs per month.
- Model: one more request on the nights that have a message.
- The user merges two pull requests, applies the migration and runs the evals, which cost money.
- Documentation: `README.md`, `docs/requirements.md`, `docs/decisions.md`, `docs/structure.md` and the skill `new-tool`.
