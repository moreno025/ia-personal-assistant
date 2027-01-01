# Proposal

## Why

The nightly review (1.8) is only seen when the user opens the app, so a night without opening it is a review without an answer. Phase 1.9 sends a notification to the devices of the user when the review is ready, even with the app closed.

## What Changes

- The settings panel has a new control to turn the notifications on and off in each device, and a button to send a test.
- When the message of the review is stored, every device with notifications receives one. Each device receives one per review at most: losing one is preferred to repeating it, because the message is still in the chat.
- If a notification certainly did not leave, the next run of the clock tries again, until 23:45. A failure never affects the review or the other devices.
- A device that is off receives it if it is turned on within 12 hours.
- The text is fixed, in the language of the interface of that device, and has no tasks or other data of the user, because it can be read on a locked screen.
- Pressing it opens the app with the chat and the review.
- Signing out turns the notifications of that device off.
- The API has two new required variables: the private key that signs the notifications and a contact for the push services.

It works on the iPhone, with the app on the home screen, and in the browsers of the desktop. The phase is closed when it is proved on the iPhone; the desktop is checked too, but does not delay it.

This change needs 1.8 closed and archived. If 1.8 ends up using Supabase Cron, only what starts the review changes, and this change stays the same.

Out of scope:

- Notifications about anything else: overdue tasks, appointments or replies of the chat.
- Answering from the notification, buttons in it and a number on the icon.
- A list of the devices, and turning off one device from another.
- Knowing whether the user saw the notification.
- Using the app without a connection.

## Capabilities

### New Capabilities

- `push-notifications`: how a device starts and stops receiving notifications, when one is sent, what it says and what happens if it fails.

### Modified Capabilities

- `web-settings`: the notifications are one more setting of this browser.
- `api-configuration`: the key and the contact of the notifications are required.

## Impact

- Database: a table `push_subscriptions`. The published version does not use it and keeps working.
- API: a use case, its storage, an adapter that sends notifications and four endpoints under `/push`. `NightlyReview` notifies as its last step. New dependency: `pywebpush`.
- Web app: a service worker, which also has to be served without a session, the settings panel, the sign-out button and the home.
- External services: those of Apple, Google, Mozilla and Microsoft, depending on the browser. They are free, need no account and receive the text encrypted.
- The user creates two pairs of keys, adds two variables to `api/.env` and to Vercel **before** merging, applies the migration and merges one pull request. Without the variables, the published API would not start.
- Documentation: `README.md`, `docs/requirements.md`, `docs/decisions.md`, `docs/structure.md` and `api/.env.example`.
