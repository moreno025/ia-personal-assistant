# Proposal

## Why

The app only works on the computer where it is developed. Phase 1.7 publishes it, so that the user can install it on the phone and use it with the computer off, while it stays private.

## What Changes

- The web app and the API are published together, as one Vercel project in Dublin, next to the database. The API has no public address: only the web app reaches it.
- The login of the app is the only barrier in the main address. The second one that `docs/requirements.md` planned, Vercel Authentication in production, is discarded by the user: signing in twice is not worth it. Vercel still protects the addresses of each single version, which nobody uses.
- Each change that reaches `main` is published on its own. `main` only accepts pull requests with the checks passed, and the other branches are not published.
- The app can be installed on the phone and the desktop, with its own name and icon, the koi of the pond, and opens without the bars of the browser.
- When there is a newer version, an open app offers to update. It never reloads on its own.
- A reply that has started is finished and stored also in Vercel, when the phone is locked in the middle.
- The address of the API is no longer needed to build the web app in Vercel, because Vercel only provides it when the app runs.
- `docs/requirements.md` adds the notice of a new version and removes the second barrier.

Out of scope:

- Notifications and the service worker (1.9), and using the app without a connection.
- The nightly review and its public path for the cron (1.8).
- A version of each branch to try it, a second hosted database and a domain of our own.
- Applying migrations automatically: the user runs them.
- Improving the illustration, beyond the icon.
- A second factor in the login, app stores, and paid plans or services.

## Capabilities

### New Capabilities

- `deployment`: how the app is published, who can reach each part and how a new version arrives.
- `web-installation`: the web app as an installed app: its identity, its use of the screen and the notice of a new version.

### Modified Capabilities

- `web-session`: the address of the API can be provided by the hosting when the app runs, instead of being required to start.

## Impact

- New `vercel.json` in the root, and a test that fails if it makes the API public.
- Web app: configuration, `proxy.ts`, the route of the chat, the layout, two new routes (the manifest and the version), the icons and the notice. No new dependencies.
- API: no change of code expected.
- GitHub: a rule that protects `main`. Vercel: a project on the free plan, with a new key of Anthropic. The user creates both, and enters every secret.
- The keys of Anthropic and of the database are also in the environment of the web server, because both parts share a project. They never reach the browser.
- Vercel Services is in beta.
- Documentation: `README.md`, `docs/requirements.md`, `docs/decisions.md` and `docs/structure.md`.
