# Tasks

The user runs every step marked with (user): keys, Vercel, merges and every command that changes a database. Nothing is pushed or published without asking. Do not start before 1.8 is closed and archived.

## 1. Data and configuration

- [x] 1.1 Update `docs/requirements.md` (table, endpoints and what is out) and record the decisions of the user in `docs/decisions.md`; verify that they match `proposal.md`
- [x] 1.2 Write the migration of `push_subscriptions` with the skill `supabase-migration`; the user applies it to the local database, and the tests of access and of each check pass
- [x] 1.3 Add `pywebpush`, both variables to `config.py` and `api/.env.example`, and invented values to the tests; verify with tests a missing key, a wrong one and a wrong contact, without their values in the error
- [x] 1.4 (user) Create the local pair of keys in a terminal of their own and write the private one and the contact in `api/.env`; verify that the API starts

## 2. Devices

- [x] 2.1 Write what a device is, with the rules of its address and its keys; verify with tests each known service, `http`, a port, a user, a similar host such as `push.apple.com.example.com`, a private address and keys of another length
- [x] 2.2 Create the port of the devices and both adapters; verify with the shared tests that registering again keeps `notified_for`, that only the first of two claims of a day succeeds, that a release only affects that day, and that those of another user are not read or changed
- [x] 2.3 Register, remove and test a device in the use case `Notifications`; verify with tests a device that arrives after the message of the review, one that was known, and a test that does not count as the one of the review

## 3. Sending

- [x] 3.1 Create the adapter `web_push.py`; verify with a fake transport the headers, that the content can be decrypted with the key of an invented device, that no redirection is followed, and the result of 201, 404, 410, 400, 403, 413, 429, 500, 503, a connection that is refused and an answer that does not arrive
- [x] 3.2 Notify the devices of a review, with the text of each language; verify with tests two devices, one that fails, one that is gone, a retry after `not_sent`, none after `unknown`, and that the log has no address
- [x] 3.3 Call it from `NightlyReview` as its last step; verify with tests an empty day, a run before the time, a message of a previous run, and that a failure keeps the review and fails the run
- [x] 3.4 Add the endpoints of `/push` and connect everything in `main.py`; verify each answer of design 7, the 401 without a session and that the public key belongs to the private one

## 4. Web app

- [x] 4.1 Create `web/public/sw.js` and exclude it from `proxy.ts`; verify with tests a readable content, one that is not, pressing with and without an open window, and that it is served without a session
- [x] 4.2 Add the four routes of `/api/push`; verify with tests the session, the origin and the 404 and 422 of the API
- [x] 4.3 Write `web/lib/push/`: state, turning on, turning off, registering again and test; verify with a fake browser each state, a permission denied, an API that does not respond, another public key and a forgotten device
- [x] 4.4 Add the notifications to the settings panel, in Spanish and English; verify with tests every state, the iPhone without installing, the test and a failure
- [x] 4.5 Register the device again when opening the app and when changing the language, and turn it off when signing out; verify with tests that no permission is requested, and that signing out works without the API
- [x] 4.6 Read the messages and open the chat when a notification is pressed; verify with tests the unsent text and a reply in progress

## 5. Final check

- [x] 5.1 Run the check command with `--database`, the build and `openspec validate --all --strict`; verify that everything passes
- [x] 5.2 Update `README.md`, `docs/structure.md` and the open problems of `PROGRESS.md`; verify that every path exists
- [x] 5.3 (user) With the local app on the desktop, turn the notifications on, send a test and run `cron.py` with a chosen time and the app closed; verify that one notification arrives, that running it again sends none, and that pressing it shows the review
- [x] 5.4 Check the panel in the browser at 390 and 1440 pixels, in both themes and both languages; verify that nothing is cut off
- [x] 5.5 (user) Apply the migration to the hosted database, create the pair of keys of production and add both variables to Vercel; verify that the published app still works
- [x] 5.6 With the permission of the user, push and open the pull request; verify that both checks pass, and the user merges it
- [x] 5.7 (user) Turn the notifications on in the installed app of the iPhone, send a test and lock the phone at once; verify that it arrives on the locked screen, with the right text
- [ ] 5.8 (user) Wait for the review of that night with the app closed on the iPhone; verify that one notification arrives, that no other one arrives in the next 20 minutes and that pressing it opens the review. Note the result in `design.md`

## Accepted without proof

On January 1, 2027, the user closed the phase without 5.8, which stays open because it was not proved. A test sent from the published app did arrive on the locked iPhone. If the notification of a real night fails, it is corrected in a new change.

## Workflow follow-up

- Turn the notifications on in the published app of the desktop. It does not delay the closing of the phase.
- Archive this change and close the phase in a last pull request.
