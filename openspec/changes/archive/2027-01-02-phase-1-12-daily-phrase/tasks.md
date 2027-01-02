# Tasks

The user runs every command that reads or changes a database.

## 1. Rules of the phrases

- [x] 1.1 Complete `docs/requirements.md` with the table `phrases`, that its rows are really deleted, and the endpoints, and set the current phase in `PROGRESS.md`; verify that they match `proposal.md`
- [x] 1.2 Create `domain/phrase.py` with the wording, its limits, the quotation marks and the comparison; verify with tests the exact limits and one more, a blank text, outer and inner quotation marks, and equal texts with other capital letters and spaces
- [x] 1.3 Add the draw to `domain/phrase.py`; verify with tests no phrases, one, two, an odd number, those never shown first, the older half, the same result for the same day, and 200 days in a row without a close repetition
- [x] 1.4 Create the port and the use case in `application/phrases.py` and the adapter in memory; verify with tests the phrase 500 and 501, a repeated text, the English version, the same phrase all day, midnight, deleting the one of today, and one deleted by another device during the draw

## 2. Storage

- [x] 2.1 Write the migration of `phrases` with the skill `supabase-migration`; the user applies it to the local database, and the tests of access, grants and checks pass
- [x] 2.2 Create the Supabase adapter; verify that the shared tests pass for both adapters, that correcting does not change `shown_on`, that a deleted phrase leaves no row, and that those of another user are not read, changed or deleted

## 3. Endpoints

- [x] 3.1 Add the five endpoints, connect them in `main.py` and hide their identifier in the access log; verify their scenarios, each code of the 422, the 404, the 503 and the day without phrases, and that the test of endpoints without a session includes them

## 4. Tab of the panel

- [x] 4.1 Create the routes `app/api/phrases`; verify with a simulated API each operation, a rejection with its code, an invalid identifier and a request from another site
- [x] 4.2 Write the types, the client, the reducer and the choice of the version in `lib/phrases/`; verify with tests the loading, each change, a change that is not saved, a phrase already deleted, the expired session and both languages
- [x] 4.3 Add the third tab; verify with tests both arrows, going around, the selected tab, and that the settings and the memories work as before
- [x] 4.4 Create the list, the forms and the confirmation in both languages; verify with tests the scenarios of the tab in `specs/web-phrases/spec.md`

## 5. Phrase of the day on the main screen

- [x] 5.1 Create `components/phrase.tsx` and load it on opening, on coming back and when the panel closes; verify with tests both versions, without author or work, without phrases and with a failure
- [x] 5.2 Place it on the phone and turn the center of the desktop into a column; verify in the browser, at 390, 768, 1024 and 1440 pixels, in both themes and languages, with the longest phrase and without any, with the notice of a new version, the chat open and the keyboard open, that nothing is covered or cut off and that the contrast is enough

## 6. Final check

- [x] 6.1 Run the check command with `--database`, the build and `openspec validate --all --strict`; verify that everything passes
- [x] 6.2 Update `README.md` and `docs/structure.md`; verify that every path exists
- [x] 6.3 The user tries with the local database: adding, correcting and deleting phrases, and changing the language; verify that the phrase stays the same after a restart
- [x] 6.4 Prepare the SQL of the first load outside the repository and check it against the rules of the domain; the user reviews the English versions, and it is verified that no file in Git contains the list
- [x] 6.5 The user applies the migration to the hosted database before merging, and runs the first load after publishing; verify that the tab counts all of them and that the phone and the computer show the same phrase

## Workflow follow-up

- Update the memory files, archive this change and commit.
