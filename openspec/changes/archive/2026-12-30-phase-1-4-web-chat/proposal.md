# Proposal

## Why

The assistant can only be used from the interactive documentation of the API, pasting a token that expires. Phase 1.4 gives it a web app, so that the user can sign in once and converse from the browser, seeing each reply as it is written.

## What Changes

- New web app in `web/`, with Next.js and TypeScript, in Spanish: a login screen and the chat.
- The browser only talks to the web app, which calls the API. The session is kept in cookies that the code of the page cannot read, and renews itself.
- **BREAKING**: `POST /chat` answers with a stream of events instead of one JSON body. Once a message is accepted the status is 200, and failures of the model or the data arrive as an event instead of a 502 or 503.
- A message that has started is processed to the end and stored, even if the browser disconnects.
- New `GET /messages`, so that the conversation is still there after reloading.
- The chat shows when the assistant is thinking, a reply that was cut off, an expired session and the confirmation of a deletion, as decided in `docs/decisions.md`.
- The look decided for the app: the landscape with the cherry tree, the koi as provisional avatar, and the Pond and Snow themes.
- The texts of the interface live in one place, ready for a second language.
- The check command also covers `web/`.

Out of scope:

- Tasks, agenda and the plan of the day (1.5). Until then the desktop only shows the landscape, the greeting and the button that opens the chat, and there are no tabs or empty sections.
- Settings, language and casualness (1.6), including the interface in English and the way to choose it.
- Deployment, installation on the phone and offline use (1.7). The web app only runs locally.
- Loading messages older than the last 50, and editing or deleting messages.
- Stopping a reply on request.
- Password recovery and sign-up: the only account is created by hand.
- Habits, phrase of the day, the other two themes and a more detailed illustration.

## Capabilities

### New Capabilities

- `web-session`: how the user enters and leaves the web app, how the session is kept and what never reaches the browser.
- `web-chat`: how the conversation is shown in the browser, including waiting, failures, retries and confirmations.
- `web-appearance`: layout on the phone and the desktop, themes and accessibility.

### Modified Capabilities

- `chat`: the reply is sent while it is written, failures arrive as events and a disconnection does not stop the message.
- `chat-history`: the stored conversation can be read by the user.

## Impact

- New code: `web/`.
- Modified code in `api/`: the model port, the Anthropic adapter, the chat use case, the HTTP adapter, the evals and their tests. There are no migrations.
- New environment variables, only in `web/.env.local`: `API_URL`, `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY`.
- New dependencies, only in `web/`: Next.js, React, the Supabase libraries, a Markdown renderer and the tools for lint and tests. The API gets none. No paid services.
- `scripts/check.py` and `.github/workflows/check.yml` need Node.js for the web checks.
- Documentation: `README.md`, `docs/decisions.md` and `docs/structure.md`.
