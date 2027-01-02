# Tasks

The user runs every command that reads or changes a database, and allows each run of the evals, which costs money.

## 1. Rules of the memories

- [x] 1.1 Update `docs/requirements.md` (fields of `memories`, the two tools, the endpoints and the limit of evals) and record the decisions of the user in `docs/decisions.md`; verify that they match `proposal.md`
- [x] 1.2 Create `domain/memory.py` with the kinds, the limit of the text and the comparison; verify with tests 200 and 201 characters with and without a reason, a blank text, and equal texts with other capital letters and spaces
- [x] 1.3 Create the port and the use case in `application/memories.py` and the adapter in memory; verify with tests the memory 50 and 51, a repeated text, correcting when full, and that correcting a deleted memory does not bring it back

## 2. Storage

- [x] 2.1 Write the migration with the skill `supabase-migration`: the table `memories` and the column `asks_to_remember`; the user applies it to the local database, and the tests of access, grants and checks pass
- [x] 2.2 Create the Supabase adapter; verify that the shared tests pass for both adapters, that a deleted memory leaves no row, and that those of another user are not read, changed or deleted
- [x] 2.3 Keep `asks_to_remember` in both histories; verify with the shared tests that it is stored and read, and that old messages have it as false

## 3. Memories in the conversation

- [x] 3.1 Add the lasting part to `Instructions` and its cache mark to the adapter of the model; verify with tests the order of the blocks, that there is no empty block without memories, and that the nightly review sends the same as before
- [x] 3.2 Write the text that describes the memories, with their numbers and without identifiers, and read them in each message; verify with tests the empty list, that the fixed block does not change, and that the model is not called if they cannot be read
- [x] 3.3 Add `save_memory` with the skill `new-tool`; verify its result, each error, correcting by number, the permission only in the next message, `changes_saved` after a failure, and that the log has no text
- [x] 3.4 Add `delete_memory` with the confirmation of the tasks; verify the first request, the confirmation, another topic, a task and a memory at once, and a restart before the answer
- [x] 3.5 Update the fixed instructions: what to save, the announcement, delicate data, wishes and tasks, when to use them and what stays in the chat; verify that no old rule contradicts them
- [x] 3.6 Extend the evals with the memories and the eight new cases, and update the limit in the skill `new-tool`; verify the checks with invented replies, without the real model
- [x] 3.7 Run the evals after telling the user the cost, first the new cases several times and then all of them; verify that all pass and record the tokens in `design.md`
- [x] 3.8 Update the plan to read the memories only when needed, as the user decided after the measurement, and `docs/`; verify that no document says that they travel in every message
- [x] 3.9 Add `view_memories` with the skill `new-tool`, the count in the current block and the obligation to read before changing; remove the cached block of 3.1 and 3.2; verify with tests that a normal message has no memory, that reading and changing in the same request is rejected, and that a confirmed deletion does not need it
- [x] 3.10 Update the fixed instructions and add the two evals; verify the new check with invented replies, without the real model
- [x] 3.11 Run the evals after telling the user the cost, first the cases of memories several times and then all of them; verify that all pass and record the tokens in `design.md`

## 4. Endpoints

- [x] 4.1 Add `GET`, `PATCH` and `DELETE` of `/memories` and hide their identifier in the access log; verify their scenarios, each code of the 422, the 404 and the 503, and that the test of endpoints without a session includes them

## 5. Tab of the panel

- [x] 5.1 Create the routes `app/api/memories`; verify with a simulated API the reading, a correction, a deletion, a rejection with its code, an invalid identifier and a request from another site
- [x] 5.2 Write the types, the client and the reducer of `lib/memories/`; verify with tests the loading, each change, a change that is not saved, a memory already deleted and the expired session
- [x] 5.3 Add the two tabs to the panel; verify with tests the arrow keys, the selected tab, Escape, and that the settings work as before
- [x] 5.4 Create the list, the form and the confirmation in both languages; verify with tests the scenarios of `specs/web-memory/spec.md`
- [x] 5.5 Check in the browser, at 390 and 1440 pixels, in both themes and both languages, with no memories and with 50; verify that no text is cut off and that the contrast is enough

## 6. Final check

- [x] 6.1 Run the check command with `--database`, the build and `openspec validate --all --strict`; verify that everything passes
- [x] 6.2 Measure with the real model one message and a second one two minutes later, with 50 invented memories and after telling the user the cost; record in `design.md` the monthly estimate for the user to accept. Accepted on January 2, 2027 with the memories read only when needed (3.8)
- [x] 6.3 The user tries with the local database: a taste, a trip with its reason, something delicate, a change, and deleting by talking and in the panel; verify that it is remembered after more than 20 messages and a restart
- [x] 6.4 Update `README.md` and `docs/structure.md`; verify that every path exists
- [x] 6.5 The user applies the migration to the hosted database before merging and repeats a short test in the published app; verify that a memory is kept and then really deleted

## Workflow follow-up

- Update the memory files, archive this change and commit.
