# Design

## Context

- `NightlyReview.run` ends when the message of today exists. The clock calls it every 15 minutes from 18:00 to 23:45, and each run does what is missing.
- `cron.py` turns any exception into a failed run without private data.
- The app is installed and its manifest has `display: standalone`, which the iPhone requires. There is no service worker.
- `web/proxy.ts` sends to `/login` every address that is not in the exceptions of its `matcher`.
- The language of the interface is a cookie of each browser, so the API does not know it.
- `Home` opens the chat when `Conversation` tells it that the last message is a new review. `Conversation` reads the messages again when the page becomes visible.

See `proposal.md` for the motivation and `specs/` for the behavior. The user chose on January 1, 2027: iPhone and desktop, closing the phase only with the iPhone, losing a notification rather than repeating it, a fixed text in the language of the interface, 12 hours of life and a button to send a test.

Checked on the same day:

- [Apple](https://developer.apple.com/documentation/usernotifications/sending-web-push-notifications-in-web-apps-and-browsers): iOS 16.4 or later, with the app on the home screen; the permission is requested in the handler of a press; each push must show a notification, or the permission is revoked; the content has 4 KB at most, the token one day at most, and `Urgency: high` asks for an immediate delivery.
- Answers of Apple: 201 accepted, 404 wrong address, 410 expired device, 400, 403 and 413 mistakes of the sender, 429, 500 and 503 temporary.
- `pywebpush` 2.5.0 can encrypt without sending, and its `py-vapid` signs with a key of 43 characters such as the ones that `npx web-push generate-vapid-keys` creates.

## Goals / Non-Goals

**Goals:**

- The review does not know how a notification travels, and a failure of it cannot damage the review.
- "Once per device" is guaranteed by the database, not by the order of the runs.

**Non-Goals:**

- A general system of notifications with types, preferences or a history.
- Guaranteed delivery: an accepted notification may not be seen.

## Decisions

### 1. The path of a notification

```text
 cron.py --> NightlyReview --> Notifications --> Notifier (port)
              1. photograph      for each device:      |
              2. message         claim, send,          v
              3. notify          release or forget   WebPush --> push service --> device
                                                                                    |
                                                                                  sw.js
```

`application/notifications.py` has the ports `SubscriptionRepository` and `Notifier`, and the use case `Notifications`. The third step runs when the message of today exists, whether this run wrote it or a previous one did. That is what makes the next run a retry.

### 2. Claim before sending

Sending and noting it down are in two systems, so they cannot be one operation. Noting it first can lose a notification; sending first can repeat it. The user prefers the first.

`push_subscriptions.notified_for` is the day of the last review that was notified. A claim is one statement:

```sql
update push_subscriptions set notified_for = :today
where id = :id and (notified_for is null or notified_for < :today)
returning id
```

Postgres locks the row, so only one of two runs receives it. Each device is claimed just before its notification: a run that stops halfway only loses one.

| Result of `Notifier.send` | When | What is done |
| --- | --- | --- |
| `accepted` | 2xx | Nothing else |
| `gone` | 404, 410 | The device is deleted |
| `not_sent` | Any other status, or the connection was never established | `notified_for` is set to null, if it is still today, and the run fails |
| `unknown` | The connection was cut or the answer did not arrive | The claim is kept and the run fails |

400, 403 and 413 are our mistakes and a retry does not repair them, but three more attempts cost nothing and the failed runs make them visible. If releasing fails, the notification is lost, not repeated.

Every device is tried before the run fails. The log has the number of each result and the status of the failures.

Alternative: a table with one row per notification. It would keep a history that nobody needs.

### 3. A device that arrives late

Registering a new device when the message of today already exists sets `notified_for` to today, so the next run does not notify something that the user has just seen. `Notifications` asks `MessageHistory.has_review`.

Registering a known device updates its keys and its language, and never `notified_for`: otherwise, opening the app at 22:40 would repeat the notification at 22:45.

### 4. Table

`push_subscriptions`: `id`, `user_id`, `created_at`, `endpoint`, `p256dh`, `auth`, `language` (`es` or `en`) and `notified_for`, with `(user_id, endpoint)` unique. It has RLS, no permissions for the public roles and only the secret key can use it, like the other tables. The name of the device of `docs/requirements.md` is left out, because no screen lists them.

A forgotten device is really deleted: it is a technical address, without value for the statistics.

### 5. Sending

`adapters/outbound/web_push.py` encrypts with `pywebpush`, signs with `py-vapid` and sends with `httpx`, without following redirects and with a limit of 10 seconds. Sending it ourselves tells apart a connection that was never established from an answer that did not arrive, which decision 2 needs, and is tested with a fake transport like the other adapters.

Headers: `TTL: 43200` and `Urgency: high`. The token lasts 12 hours and its `aud` is the origin of the address.

The content is `{"title", "body"}`, already in the language of the device. The text does not say "today", because it can arrive the next morning:

| | Title | Body |
| --- | --- | --- |
| es | Revisión del día | Ya puedes ver cómo ha ido. |
| en | Review of the day | See how it went. |

It is the same whether or not something was left undone, so it is always true and reveals nothing. The test has its own text.

Alternative: writing the encryption with `cryptography`, which is already installed. It is a standard that is easy to get wrong in silence.

Alternative: declarative web push, without a service worker. It only exists in Safari, so the desktop would need the service worker anyway.

### 6. Known addresses only

The API sends requests to an address that arrives from a browser. It must be `https`, without a user or a port, and its host one of: `*.push.apple.com`, `fcm.googleapis.com`, `*.push.services.mozilla.com` or `*.notify.windows.com`. The rule is checked when registering, and the keys too: 65 bytes for `p256dh` and 16 for `auth`. A wrong key would only fail at night.

### 7. Endpoints

| Endpoint | Body | Answer |
| --- | --- | --- |
| `GET /push/key` | | The public key |
| `POST /push/subscribe` | endpoint, keys, language | 204, also if it was known; 422 |
| `POST /push/unsubscribe` | endpoint | 204, also if it was not known |
| `POST /push/test` | endpoint | 204 sent; 404 not registered or gone; 503 not sent |

The address of the device goes in the body, never in the path, so that no log has it. The web app has a route for each one, with `forwardToApi` and `forwardChange`, which already check the session and the origin.

The public key is calculated from the private one. A second variable in the web app could belong to another pair, and every notification would be rejected with 403.

### 8. The service worker

`web/public/sw.js` has two handlers and no cache, so it cannot serve an old version of the app:

- `push`: always shows a notification. If the content cannot be read, it shows the name of the app, because an invisible push makes Safari revoke the permission.
- `notificationclick`: focuses an open window and sends it a message, or opens `/`.

The message is needed on the desktop: a window behind another one was already "visible", so the focus alone does not make `Conversation` read again. `Conversation` reads the messages when it arrives, and `Home` opens the chat. Nothing is reloaded, so the draft stays.

`proxy.ts` excludes `sw.js`: a redirection to the login makes the registration of a service worker fail. It is the same file for everybody.

### 9. The panel

The state comes from the browser each time that the panel opens: `unavailable`, `denied`, `off` or `on`. It is `on` if there is a subscription made with the current public key. `web/lib/push/` has the functions that talk to the browser, and the component only draws the state.

The iPhone only accepts the request of the permission during the press, so the key and the service worker are prepared when the panel opens, and the handler asks for the permission before anything else. If the API then rejects the device, the subscription of the browser is removed: the panel must not say `on` when nobody will send anything.

When a test answers 404, the subscription of the browser is also removed and the panel asks to turn them on again, which creates a new one.

### 10. Opening the app and signing out

`Home` registers the existing subscription again when it is shown and when the language changes. It never asks for the permission and ignores a failure.

Signing out tells the API, with a limit of 3 seconds, removes the subscription from the browser and then closes the session, whatever the result was. If the API did not know, the push service answers 410 on the next notification and the device is deleted.

A session that expires on its own does not turn them off: the text has nothing private, and pressing it leads to the login.

### 11. Configuration

`VAPID_PRIVATE_KEY` and `VAPID_CONTACT` are required, like the rest. Each environment has its own pair, so the local API cannot notify the devices of the published app. The contact is a variable because the repository is public; it can be the address of the app instead of an email.

## Risks / Trade-offs

- [The variables are not in Vercel when merging] → The published API would not start. They are added before, and the previous version can be published again.
- [The iPhone can only be proved in the published app, which needs HTTPS] → Everything except the iPhone is proved on the desktop with the local app, and the test button proves the iPhone without waiting for the night.
- [A notification is lost if a run stops between the claim and the sending] → Accepted by the user. The message is in the chat.
- [Changing the private key disables every device] → The panel shows them as off. The key is kept in the password manager of the user.
- [The push service deletes a device that the browser still believes registered] → Opening the app registers it again and the next notification deletes it, without notifying. The test button shows it and repairs it.
- [Apple asks not to renew the token more than once per hour] → There is one per device and night. Many tests in a row could be rejected, and the panel would say that it was not sent.
- [`pywebpush` brings `aiohttp` and `requests`, which are not used] → Some more weight in the function. Accepted instead of writing the encryption.
- [The user can see the review before a late retry] → The notification arrives anyway. Knowing what was read is not worth it.

## Migration Plan

1. Close 1.8 and create the branch from `main`.
2. The user applies the migration to the local database and, when everything works, to the hosted one. It only adds a table.
3. The user adds both variables to Vercel, for production.
4. Pull request. The user merges it, turns the notifications on in the iPhone and sends a test.
5. Going back: the previous version of Vercel is published again. It ignores the table and the variables. The service worker stays in the devices and does nothing, because nobody sends anything.
