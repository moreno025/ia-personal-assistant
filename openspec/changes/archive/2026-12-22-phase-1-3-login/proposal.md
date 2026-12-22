# Proposal

## Why

Anyone who reaches the API can read and change the tasks through `/chat`, and spend money with every message. The API cannot be deployed, or hold real data safely, until it knows who is calling and accepts only its user.

## What Changes

- **BREAKING**: `POST /chat` requires a Supabase access token. Without a valid one it responds 401, and with the token of any other user, 403.
- The API verifies the token itself, with the public keys of the Supabase project.
- `USER_ID` keeps its value but gains a second role: besides choosing whose data is used, it is the only user allowed in.
- `GET /health` stays open. Any other endpoint must be protected, and a test fails if one is not.
- `/docs`, only in development, gets a button to enter the token.
- The invented user of the local database gets a password, without deleting existing data, and a command obtains a token by asking for the credentials.
- Tokens of the hosted project last 15 minutes instead of one hour.
- The database stays closed to sessions: a real token must not reach the tables without going through the API, and this is tested.

Out of scope:

- The login screen, keeping the session open, renewing it and signing out (1.4, with the web app).
- Deployment and Vercel Authentication, the second barrier (1.7).
- Access for the cron, which has no session (1.8).
- Sign-up, password recovery, two-factor authentication and other login methods. The account is created by hand.
- Changes to the tables or their access rules: the API keeps using the secret key and filtering by user.

## Capabilities

### New Capabilities

- `access-control`: who can use the API, how a session is checked and what happens when it is not valid.

### Modified Capabilities

- `api-configuration`: `USER_ID` also decides who is allowed in.
- `data-storage`: a session does not open the database, and the invented user exists only in the local one.
- `chat`: sending a message requires a session, also from the interactive documentation.

## Impact

- New code: `api/application/access.py`, `api/adapters/outbound/supabase_sessions.py`, `api/get_token.py` and their tests.
- Modified code: `api/adapters/inbound/http.py`, `api/main.py`, `supabase/seed.sql`, `supabase/tests/`, and the tests of HTTP, entry point, architecture and database.
- New dependency: `pyjwt` with its `crypto` extra, which installs `cryptography`. No new environment variables or paid services.
- Hosted Supabase project: the user checks that it signs tokens with an asymmetric key, that sign-up is disabled, that no other account exists, and that the account has a long, unique password. The user also reduces the duration of the tokens.
- Local setup: in an existing local database, the user runs the seed once from the local dashboard. Its data is kept.
- Documentation: `README.md`, `docs/decisions.md` and `docs/structure.md`.
