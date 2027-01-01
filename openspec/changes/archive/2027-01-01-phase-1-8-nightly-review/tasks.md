# Tasks

The user runs every step marked with (user): merges, Vercel and every command that changes a database. Nothing is pushed or published without asking.

## 1. Prove the clock

- [x] 1.1 Add `vercel-schedules` and create `api/cron.py`, which only creates the configuration, reads the settings from the database and logs whether each step worked; verify with a test that calls the registered function that it logs no value and fails when a step fails
- [x] 1.2 Add `schedules` to `vercel.json` and extend `web/deployment.test.ts`; verify the file against the schema of Vercel, and that the test fails with a schedule that has a `path`
- [x] 1.3 With the permission of the user, push the branch and open the pull request; verify that both checks pass, and the user merges it
- [ ] 1.4 (user) Start the schedule by hand with `vercel schedules invoke` and wait for one run on its own between 18:00 and 23:45; verify in the log that the configuration and the database work, that both services still work and that `/cron/review` does not start anything. Note the result in `design.md`; if it fails, stop and update this change for Supabase Cron

## 2. Data

- [x] 2.1 Update `docs/requirements.md` (clock without a public path, tables, tools, endpoints and phase 1.8) and record the decisions of the user in `docs/decisions.md`; verify that they match `proposal.md`
- [x] 2.2 Write the migration with the skill `supabase-migration`: table `reviews`, `closed_at` and `deleted_at`, `review_time` and `review_date`; the user applies it to the local database, and the tests of access and of each check pass, also with the rows that the published version writes

## 3. Closed and deleted tasks

- [x] 3.1 Keep `closed_at` when completing, skipping and setting back to pending; verify with tests each scenario of the spec, in both adapters
- [x] 3.2 Hide the deleted tasks in both adapters, and correct what the tool and the texts say about deleting; verify with the shared tests that no read returns them, that a late save does not bring them back and that the row still exists in Supabase

## 4. Time of the review

- [x] 4.1 Add the time to the settings, their rules and both adapters; verify with tests 18:00, 23:00, the values just outside and one that is not a quarter
- [x] 4.2 Add it to `/settings`, to `change_settings` and to what the model reads about the settings; verify the response, the 422, the error of the tool and that the fixed block does not change

## 5. The review

- [x] 5.1 Write in `domain/review.py` what a review is and when it is due; verify with tests one minute before, the exact time, after midnight and the two changes of the clock
- [x] 5.2 Add the read of the tasks closed in a day, and calculate the three lists; verify with tests an overdue task completed today, a task of the week on Wednesday and on Sunday, and midnight in Madrid
- [x] 5.3 Create the port of the reviews and both adapters; verify with the shared tests that a second save returns the first review, and that those of another user are not read or changed
- [x] 5.4 Store the message of a review and mark it in `GET /messages`; verify in both adapters that only the first one of a day is kept
- [x] 5.5 Send the reviews to the model as design 6 says; verify with tests a review as the only message, one in the middle, a reply without its question and a deletion that a review interrupts
- [x] 5.6 Create the use case that saves the review and writes its message; verify with tests an empty day, a repeated run, a failure of the database, one of the model followed by a good run, 25 undone tasks, the practice mode and that the log has no titles
- [x] 5.7 Call the use case from `cron.py`, with the option to choose the time in development; verify that it is rejected in production, that the schedule covers every allowed time and that `application/` cannot import `vercel`

## 6. Answering

- [x] 6.1 Add the tool `save_review_reasons` with the skill `new-tool`, and the rules of the review to the instructions; verify its result, two reasons, an old review, each error and that the log has no reason
- [x] 6.2 Extend the evals with a review, its message and its reasons, raise the limit to 30 also in the skill `new-tool`, and add four cases: the message of a review, an answer with several decisions and a reason, an answer without a day or a reason, and the change of the time; verify the checks with invented replies, without the real model
- [x] 6.3 Run the evals after telling the user the cost, first the new cases several times and then all of them; verify that all pass and record the tokens in `design.md`

## 7. Web app

- [x] 7.1 Add the time to the settings panel, in Spanish and English; verify with tests the values offered, a change and one that is not saved
- [x] 7.2 Read the messages again when returning to the app; verify with tests the unsent text, a reply in progress, a failed message and a failure of the connection
- [x] 7.3 Show the chat when a review arrives; verify with tests the opening, a review already answered, closing the chat and that the focus does not move
- [x] 7.4 Check it in the browser at 390 and 1440 pixels, in both themes and both languages; verify that the message is in view and nothing is cut off

## 8. Final check

- [x] 8.1 Run the check command with `--database`, the build and `openspec validate --all --strict`; verify that everything passes
- [x] 8.2 (user) With the local database and the real model, run `cron.py` with a chosen time, open the app and answer with a move, a deletion and a reason; verify the tasks, the row of the review, and that running it again changes nothing
- [x] 8.3 Update `README.md`, `docs/structure.md` and the open problems of `PROGRESS.md`, including the permission to delete rows that a later migration must remove; verify that every path exists
- [x] 8.4 (user) Apply the migration to the hosted database; verify that the published app still works
- [x] 8.5 With the permission of the user, push and open the second pull request; verify that both checks pass, and the user merges it
- [ ] 8.6 (user) Wait for the review of that night with the computer off; verify that it is saved after the chosen time, that the message appears when opening the app on the phone and on the desktop, and that answering changes the tasks

## Accepted without proof

On January 1, 2027, the user closed the phase without 1.4 and 8.6, which stay open because they were not proved. If the schedule does not start on its own, or the review fails on a real night, it is corrected in a new change.

## Workflow follow-up

- Archive this change and close the phase in a last pull request.
