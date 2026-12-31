# Tasks

The user runs every step marked with (user): GitHub settings, Vercel, secrets and the hosted database. Nothing is pushed or published without asking.

## 1. Configuration for two environments

- [x] 1.1 Update `docs/requirements.md` (notice of a new version, private API, and no second barrier, also in what it says about the cron and the watch) and record the decisions of the user in `docs/decisions.md`; verify that they match `proposal.md`
- [x] 1.2 Divide the configuration into `readSupabaseConfig` and `readApiUrl`, and use each one where design 2 says; verify with tests every variable missing or wrong, inside and outside Vercel, and that no error shows a value
- [x] 1.3 Answer 503 and log the name of the variable when `API_URL` is missing at runtime; verify with a test, and that `next build` finishes with `VERCEL=1` and without `API_URL`, and fails without both

## 2. The two services

- [x] 2.1 Create `vercel.json` and add `.vercel` to `.gitignore`; verify it against the schema of Vercel, including the pattern that disables the other branches
- [x] 2.2 Write `web/deployment.test.ts`; verify that it fails when a rewrite points to the API, the region changes or another branch is published
- [x] 2.3 Run both services with `vercel dev --local` and the local database; verify that the login, a message and a task work, and that `/health` does not reach the API

## 3. Replies that survive a disconnection

- [x] 3.1 Divide the stream of `POST /chat` and read one copy to its end with `after()`; verify with tests that the stream of the API is read completely when the browser cancels, that the text still arrives in pieces and that a failure of the API does not break the server
- [x] 3.2 Check it with the production build and the local API, closing the page in the middle of a long reply; verify that the whole reply is stored

## 4. Installable app

- [x] 4.1 Draw `icon.svg` and show it to the user at the size of a home screen, cut as a circle and as a rounded square; verify that the user approves it
- [x] 4.2 Create the PNG copies; verify their sizes, that the koi fits in the safe area of the circular cut and that the one for the iPhone has no transparency
- [x] 4.3 Create the manifest and its link with credentials, the icons in the metadata and their exception in `proxy.ts`; verify with tests the name in both languages, the link, and that they answer without a session while the pages still go to the login
- [x] 4.4 Use the whole screen: `viewport-fit`, safe areas and `theme-color` in both themes; verify in the browser at 390 and 1440 pixels with simulated insets, with the keyboard open and with the settings panel
- [x] 4.5 Check in Chrome that the app is recognized as installable; verify that it installs on the desktop and opens in its own window

## 5. Notice of a new version

- [x] 5.1 Create `GET /api/version` and the function that decides the notice; verify with tests each row of the table of design 6
- [x] 5.2 Create the notice in Spanish and English and show it in the home; verify with tests that it appears when returning, that nothing reloads on its own, that the draft is kept and that a screen reader announces it
- [x] 5.3 Check it in the browser at 390 and 1440 pixels, in both themes; verify that it does not cover the field to write, the tabs or the button "Hablar"

## 6. Ready to publish

- [x] 6.1 Write in `README.md` how the app is published, updated and rolled back, the variables of Vercel and the rule of the compatible migrations; verify that each variable matches `api/config.py` and `web/lib/server/config.ts`
- [x] 6.2 Run the check command with `--database`, the build and `openspec validate --all --strict`; verify that everything passes
- [x] 6.3 (user) Protect `main` in GitHub with a mandatory pull request and the checks `check` and `database`; verify that the rule is active in that branch
- [x] 6.4 With the permission of the user, push the branch and open the pull request; verify that both checks pass, and the user merges it

## 7. Publishing

- [ ] 7.1 (user) Check that the hosted database has every migration, that sign-up is disabled and that the account has a long password that is not used anywhere else
- [x] 7.2 (user) Create the empty Vercel project, leave its protection in Standard Protection and enter the eight variables only for Production, with a new key of Anthropic; verify that `API_URL` is not among them
- [x] 7.3 (user) Connect the repository; verify that the first version is published in Dublin and that both services are built
- [x] 7.4 Without a session, request the main address, `/api/messages`, `/api/agenda`, `/api/settings`, `/health` and the address of the version; verify the login screen, the three 401, that `/health` does not reach the API and that the last one asks to sign in to Vercel. Verify also that registering in the hosted project is rejected
- [ ] 7.5 (user) In the desktop, sign in, send a message, change a task and a setting; verify that the text arrives in pieces, and note in `design.md` the time of the first request after a while

## 8. On the phone

- [x] 8.1 (user) Install the app on the iPhone, sign in inside it, close it and open it again; verify that the name, the icon and the whole screen are right, and that the session is still open
- [x] 8.2 (user) With the computer off and mobile data, talk to the assistant; verify that the reply is seen while it is written
- [x] 8.3 (user) Lock the phone in the middle of a long reply and return after a minute; verify that the complete reply is stored
- [ ] 8.4 Correct what the tests find, in another pull request; verify when it is published that the open app shows the notice of a new version and that updating keeps the draft
- [x] 8.5 Update `docs/structure.md` and the open problems of `PROGRESS.md` with the results; verify that every path exists

## Workflow follow-up

- Archive this change and close the phase in a last pull request.
