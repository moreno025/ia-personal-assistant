# Design

## Context

The API answers `POST /chat` with one JSON body when everything has finished, requires a bearer token and has no CORS. `web/` does not exist. The look, the navigation and the states of the chat were decided on December 30, 2026 (`docs/decisions.md`). See `proposal.md` for the motivation and `specs/` for the behavior.

Checked on December 30, 2026:

- Documentation of Next.js 16: `middleware.ts` is now `proxy.ts`, runs on Node.js and must not be the only access check. A Route Handler can return a stream and has no protection of its own against other sites. Compression and intermediate servers can hold back a stream.
- Documentation of Supabase: `@supabase/ssr` keeps the session in cookies; its client must be created for each request; responses that write the session must not be cached; a refresh token can be reused for 10 seconds.
- Installed Anthropic SDK (2.24.0): `messages.stream` accepts the parameters that the adapter already uses and gives both the text as it arrives and the final message.
- Current versions: Next.js 16.5.3, React 19.3.1, `@supabase/ssr` 0.12.7. Node.js 24 is installed.

## Goals / Non-Goals

**Goals:**

- The code of the page never has a token or the address of the API.
- `Chat` keeps its rules and its order; streaming is added around it.
- The fast tests need no network, no Supabase and no model.

**Non-Goals:**

- Offline use and service worker (1.7).
- Protection against two devices that send a message at the same moment.
- A library of components. There are few, and the look is our own.

## Decisions

### 1. The browser only talks to Next.js

Chosen by the user. The browser calls `/api/chat` and `/api/messages` of the web app; their Route Handlers read the session, add the bearer token and return the body of the API as it arrives.

Alternatives:

- The browser calls FastAPI directly: it needs CORS with different origins in each environment, a token readable by the page, and passing the protection of Vercel in two places.
- `rewrites` of Next.js: less code, but it cannot turn the cookie into the header, so the page would need the token.

The cost is one more step, which must not hold back the text. It is the first task: if it cannot be solved, the decision is reviewed with the user before building anything else. The response uses `Cache-Control: no-store, no-transform`, because `no-transform` avoids compression, and `X-Accel-Buffering: no`.

The API still checks every request. The web app does not replace that check: it only decides which screen to show.

### 2. Session in HttpOnly cookies

Only the server of Next.js uses Supabase, with `createServerClient` and cookies `HttpOnly`, `SameSite=Lax` and, outside the local machine, `Secure`. The documentation of Supabase says that `HttpOnly` is not necessary because its browser client needs the tokens. Here there is no browser client, so nothing is lost and injected code could not take the session away.

| Part | What it does with the session |
| --- | --- |
| `proxy.ts` | On pages: renews it, and sends the visitor to the login or to the chat |
| Server Actions of the login | Sign in and sign out |
| Route Handlers | Read it, renew it if needed and send the token to the API |

Pages cannot write cookies while they are drawn, which is why `proxy.ts` is needed. It does not cover `/api/*`, where the handlers answer 401 instead of redirecting.

A failure of the network while renewing is not an expired session: it becomes a 503 and the cookies stay. Only a rejection by Supabase becomes a 401.

The library needs two corrections for this. It retries for almost 30 seconds, so every attempt together has a limit of 5. And it deletes the session after a 429, which is temporary, so a 429 is read as a 503.

`proxy.ts` checks the signature of the token with the public keys, because anybody can write a cookie. It only redirects visits: a Server Action is a `POST` to its page, and redirecting it would repeat it in another one.

After signing in, the first request to the API confirms that the account is the authorized one. A 401 or 403 of the API closes the session, also later: otherwise the login would send the visitor back to the chat. If the API does not respond, the user enters and the chat says so. `USER_ID` is not copied to the web app, so there is one place that decides.

### 3. Requests from other sites

`SameSite=Lax` already stops the cookies in a `POST` from another site. The handler of the chat also requires `Content-Type: application/json` and an `Origin` equal to its own host. Server Actions compare the origin on their own; a test confirms it instead of assuming it.

### 4. Format of the stream

One JSON object per line (`application/x-ndjson`):

```text
{"type":"text","text":"Voy a guard"}
{"type":"discard"}
{"type":"text","text":"Guardado."}
{"type":"done","reply":"Guardado.","created_at":"2026-12-30T18:00:00Z","awaits_deletion":false}
{"type":"error","code":"unavailable","changes_saved":true}
```

- `discard` exists because the model can write before asking for a tool, and nobody knows that it will until it does. Waiting to be sure would remove the benefit of streaming.
- `done` repeats the whole reply, so the page ends with the stored text even if it misread a piece.
- A stream that ends without `done` or `error` is a lost connection.

Alternative: Server-Sent Events. Its advantage is `EventSource`, which reconnects alone, but it only makes `GET` requests, so the page would have to read it by hand anyway.

Failures after accepting the message are always events, never a 502 or 503. Keeping both would need to wait for the first text before answering, and the page would have two ways to fail. The web app is the only client, so breaking the previous format costs nothing.

### 5. Streaming inside the API

- `ChatModel.generate` receives one more argument, `on_text`, a function called with each piece of text, and still returns the complete `ModelReply`. `Chat.reply` receives `on_event` and returns the finished reply with its instant and whether it awaits a deletion.
- `AnthropicModel` uses `messages.stream`, calls `on_text` for each piece and builds the reply from the final message. Errors in the middle of the text can have other types than those of the first connection: both become `ModelUnavailableError`, and a test cuts the connection to prove it. The SDK only retries the connection, which is what the spec asks for. When a response is cut off, the log has the tokens known until then.
- `Chat` sends `discard` when a reply asks for tools and had text.

Alternative: turning `generate` and `reply` into generators. The result of a generator is awkward to read in Python, and if the client leaves, the generator stops halfway, which is what must not happen.

Evals with the stream, on December 30, 2026: 15 of 15 in one run, as in phase 1.2, for 0.10 USD (106,075 input tokens, 83,814 of them read from the cache and 22,155 written to it, and 3,792 output tokens).

### 6. A thread per message

The endpoint starts a thread that runs `chat.reply` and puts the events in a queue; the response reads that queue. If the client leaves, only the reading stops: the thread finishes and stores the reply. Otherwise, locking the phone could leave a task created and no trace of it in the conversation.

Any unexpected error in the thread also ends in an `error` event, so the response never waits forever.

On Vercel, whether the function keeps running after the client leaves must be checked in 1.7. If it does not, the retry of decision 8 still avoids most repetitions.

### 7. Structure of the web app

| Path | Content |
| --- | --- |
| `app/page.tsx`, `app/login/` | The two screens |
| `app/api/chat/route.ts`, `app/api/messages/route.ts` | Calls to the API |
| `proxy.ts` | Session on pages |
| `lib/server/` | Configuration, session and API client; marked with `server-only`, except the configuration, which `next.config.ts` also loads |
| `lib/chat/` | Reading of the stream and state of the conversation, in plain TypeScript |
| `lib/texts/` | Texts of the interface, one file per language |
| `components/` | Landscape, koi, conversation, field to write, theme button |

`lib/chat/` does not import React or Next.js, so the difficult part (pieces cut in the middle of a line or of an accented letter, discards, failures, retries) is tested without a browser. The state is a reducer: a function that receives the state and an event and returns the new state.

Styles use CSS Modules and variables for the colors. Tailwind is not used: the themes are a list of variables, and there are few components.

### 8. Retrying

The page remembers the instant of the last stored message that it knows, from `GET /messages` or `done`. Before sending again, it requests the messages:

- If a newer one is this message, it was answered: it shows the stored conversation. Being newer is not enough, because it can be another message, whose reply was lost before or that was sent from another device.
- If not, it sends the message again.

Nothing can be sent until the stored messages have been loaded, because without that instant a retry could not tell an old message from its own. If the user sends another message instead of retrying, the failed one stays on screen until the page is reloaded.

Alternative: an identifier for each message, stored in the database. It would also cover a message still in progress, but needs a migration. In that case the message could be answered twice; the assistant already looks for existing tasks before creating one. It is reviewed if it happens in real use.

### 9. Unsent text

The text being written, and a message without an answer when the session expires, are kept in `sessionStorage`: they survive the login screen, disappear with the tab and are deleted when signing out. When the session expires, the message returns to the field, before the text being written. The conversation is never stored in the browser.

### 10. Confirming a deletion

`awaits_deletion` comes from the deletion requests that the API already stores with each reply. The buttons send "Sí, bórralo" and "No, no lo borres" as ordinary messages, so the rule that protects the data stays in one place: the API only deletes if the next message confirms it.

### 11. Look

The landscape and the koi are SVG written as components, based on the approved mock-up. The branches come from a fixed seed, so the server and the browser draw the same tree. `next/font` serves Shippori Mincho for titles and Figtree for the rest from our own address.

The theme is stored in a cookie that is not secret, so the server already sends the page with it and there is no flash of the other one. The greeting depends on the clock of the device, so it is written in the browser.

The conversation stays mounted when the chat is closed on the desktop, so a reply in progress is not lost.

Replies are shown with `react-markdown`, which does not interpret HTML, and with images disabled: loading one would tell another server what the message contains.

### 12. Texts of the interface

Every text is in `lib/texts/es.ts`, and the components take it from there. Its type is the list of texts that a language must have, so when `en.ts` arrives in 1.6, a missing translation is a type error. Dates use `Intl` with the language of the interface. A lint rule rejects texts written directly in a component.

Alternative: a translation library. It adds language in the addresses, plurals and loading by parts, which two languages and a few screens do not need.

"Sí, bórralo" and "No, no lo borres" are also there: they are messages to the assistant, which understands both languages.

### 13. Configuration

`API_URL`, `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` are read and validated in one file, loaded from `next.config.ts` so that a mistake prevents starting. None uses the prefix `NEXT_PUBLIC_`, which would send it to the browser. `web/.env.example` documents them, and `.gitignore` already covers the local copy.

`next typegen` and `next build` load that file too, so the check command and the workflow give them invented values. Alternatives: validating only when the server starts, which would build a wrong deployment without a warning; or a variable that skips the validation, which could reach production.

The scripts listen only on `127.0.0.1`, because by default Next.js accepts connections from the whole network.

### 14. Checks

`scripts/check.py` adds the lint, types and tests of `web/`, and says how to install the packages if they are missing. In GitHub Actions, `npm ci` and `next build` run too. Tests use Vitest, and those of the conversation simulate the browser with jsdom and Testing Library.

What only a real browser shows (cookies, layout, keyboard, streaming from end to end) is checked by hand in this phase with the local database, following the final tasks. Automated browser tests are proposed when there are more screens.

## Risks / Trade-offs

- [Something between the API and the page holds back the text] → it is the first task, in development and with the production build. It is checked again on Vercel and on an iPhone in 1.7.
- [The access token expires during a long reply] → the API checks it only when the message arrives.
- [Two requests renew the session at once] → Supabase accepts the same refresh token for 10 seconds.
- [The session is lost if the new cookies are not sent] → every response that renews it writes them; a test covers the stream, which sends its headers before the text.
- [The text of a discarded piece is seen for a moment] → accepted; the final reply is always the stored one.
- [New tools are not compatible with each other, such as the latest TypeScript with the lint] → the versions that `create-next-app` installs are used and fixed in `package-lock.json`.
- [A message in progress is sent again] → see decision 8.

## Migration Plan

1. The API changes first, tested from `/docs`, and then the web app.
2. The user creates `web/.env.local` with the values of the local database.
3. The final test uses the local database and invented data; then the user repeats a short one with the hosted project.

To go back, revert the commit. There are no migrations, and the stored messages do not change.
