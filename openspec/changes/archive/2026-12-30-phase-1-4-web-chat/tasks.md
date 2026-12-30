# Tasks

The user runs every command that changes a database or signs in to the hosted project.

## 1. Foundations and streaming test

- [x] 1.1 Create `web/` with `create-next-app` (TypeScript, ESLint, no Tailwind), remove the example content and add Vitest; verify that the empty page opens, and that lint, types, a first test and `npm run build` pass
- [x] 1.2 With a temporary endpoint that sends one line per second and a temporary Route Handler, verify with the development server and with the production build that the browser receives each line when it is sent; then remove both. If it fails, stop and review decision 1 with the user
- [x] 1.3 Add the web checks to `scripts/check.py`; verify that a lint, a type and a test error each make it fail, and that it explains what to do without `node_modules`
- [x] 1.4 Add Node.js, `npm ci`, the web checks and the build to `.github/workflows/check.yml`; verify that the same commands pass locally from a clean installation

## 2. Streaming in the API

- [x] 2.1 Add `on_text` to the `ChatModel` port and to the fake models of the tests and evals; verify that types and tests pass
- [x] 2.2 Use `messages.stream` in `AnthropicModel`; verify with a simulated connection the pieces of text, tool calls, refusal, length limit, tokens, two attempts before any text and none after it, and a connection cut in the middle
- [x] 2.3 Make `Chat.reply` send text and `discard` events and return the reply, its instant and `awaits_deletion`; verify each scenario of `specs/chat/spec.md` that depends on it
- [x] 2.4 Make `POST /chat` answer with the stream from a thread; verify the format, the 401, 403 and 422 without a stream, the failures as events, an unexpected error, and that a client that disconnects does not prevent storing the reply
- [x] 2.5 Verify that the log tests still pass and also cover the stream and a cut-off response
- [x] 2.6 Run the evals with the real model, after telling the user the cost; verify that the results are the same as before
- [x] 2.7 Update the use of `/docs` in `README.md` and record the stream of events in `docs/decisions.md`; verify that the documented steps work as written

## 3. Reading the conversation

- [x] 3.1 Add `GET /messages` to the private router, with its use case; verify the scenarios of `specs/chat-history/spec.md`, and that the test that calls every endpoint without a token includes it

## 4. Session in the web app

- [x] 4.1 Read and validate the configuration and create `web/.env.example`; verify with tests a missing variable, an address without HTTPS and a secret key, and that no error shows a value
- [x] 4.2 Create the session client with its cookies and `proxy.ts`; verify with tests the redirections, the renewal, a rejected session and a login service that does not respond
- [x] 4.3 Create `lib/texts/es.ts` and the lint rule against texts written in the components; verify that the check fails with one and names its file
- [x] 4.4 Create the login screen and the actions to sign in and sign out; verify with tests the four results of signing in, and in the browser that the cookies are `HttpOnly`
- [x] 4.5 Create the Route Handlers of the chat and the messages; verify with a simulated API the token, the untouched stream, the renewed cookies, the statuses 401, 403 and 503, and the rejection of another origin and another content type
- [x] 4.6 Add the headers against indexing and embedding; verify them on both screens
- [x] 4.7 Document in `README.md` how to configure and start the web app, and record the session in cookies in `docs/decisions.md`; verify the steps from a clean copy of the example

## 5. Conversation

- [x] 5.1 Write the reader of the stream in `lib/chat/`; verify with tests lines and accented letters cut in any position, several lines together and an end without a final event
- [x] 5.2 Write the reducer of the conversation; verify with tests sending, text, discard, end, failure with and without text, expired session and the last deletion question
- [x] 5.3 Write the retry; verify with tests the reply that was stored, the one that was not, and messages that cannot be loaded
- [x] 5.4 Create the conversation and the field to write, with thinking, error, retry, expired session and deletion buttons; verify the scenarios of `specs/web-chat/spec.md` with a simulated API
- [x] 5.5 Show the replies with safe formatting; verify with a test that an image, HTML and a `javascript:` link are not loaded or run
- [x] 5.6 Keep the unsent text and delete it when signing out; verify both with tests

## 6. Look

- [x] 6.1 Define the variables of the two themes, the fonts and the theme button with its cookie; verify the contrast of every pair of colors with a test, and that reloading in Snow does not show Pond
- [x] 6.2 Create the landscape and the koi, based on the mock-up; verify that there are no differences between the server and the browser in the console, and that the koi stops with reduced motion
- [x] 6.3 Create the phone and desktop layouts and the greeting; verify at 390 and 1440 pixels the scenarios of `specs/web-appearance/spec.md`, and with tests the limits of the hours of the greeting
- [x] 6.4 Check the keyboard, the focus when opening and closing the chat, and the announcements of the screen reader; verify that each reply is announced once
- [x] 6.5 The user reviews both themes on the phone size and on the desktop; verify that their corrections are applied (accepted as a first version; getting closer to the visual reference is recorded as technical debt in `PROGRESS.md`)

## 7. Final check

- [x] 7.1 Run the check command with and without `--database`, the build and `openspec validate --all --strict`; verify that everything passes
- [x] 7.2 With the local database: sign in, converse, create a task, delete it with the buttons, reload, change the theme and sign out; verify that everything works and that neither the log nor the page has tokens
- [x] 7.3 Stop the API in the middle of a reply, disconnect the browser in another one and end the session in a third; verify the message of each case, that no text is lost and that retrying does not repeat an answered message
- [x] 7.4 The user configures the hosted project only for this test and signs in with their account; verify that a message is answered and that the session renews itself after 15 minutes
- [x] 7.5 Update `docs/structure.md` and the status in `README.md`; verify that every path exists

## Workflow follow-up

- Update the memory files, archive this change and commit.
