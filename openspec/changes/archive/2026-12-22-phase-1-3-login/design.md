# Design

## Context

`create_app` receives `Chat` and registers `/health` and `/chat` without any check. `main.py` creates the Supabase adapters with `USER_ID`, and they filter every request by it. The tables have no access for the public roles. See `proposal.md` for the motivation and `specs/` for the behavior.

Checked on December 22, 2026:

- The documentation of Supabase: new projects sign with an asymmetric key by default; the public keys are at `/auth/v1/.well-known/jwks.json`, cached for 10 minutes by their network; the issuer is `<project>/auth/v1` and the audience `authenticated`.
- `pyjwt` 2.15.1 and `cryptography` 51.0.1 install next to the current FastAPI, and `pyjwt` includes types.
- A real token of the local database: algorithm `ES256`, issuer `http://127.0.0.1:55321/auth/v1` and audience `authenticated`. A database test checks it.

## Goals / Non-Goals

**Goals:**

- A new endpoint cannot be left open without a test failing.
- `domain/`, `Chat` and `Tasks` do not know that sessions exist.
- The fast tests need no network and no Supabase.

**Non-Goals:**

- Roles, permissions or several users.
- Using the token to access the database. It would make RLS apply to the API, but the cron has no session; see `docs/decisions.md`.

## Decisions

### 1. Verify the signature in the API

Chosen by the user. Supabase signs each token with a private key, and the API checks it with the public one, so a request does not need a call to Supabase.

Alternative: ask `GET /auth/v1/user` in every request. It needs no new dependency and notices a closed session earlier, but adds a network call to each request and makes every request depend on Auth.

The cost: a token already issued works until it expires, even after signing out. In an emergency, stopping the API cuts the access at once.

To reduce it, the user sets the duration to 15 minutes (900 seconds) in the hosted project. Supabase advises against less than 5. The web app will renew the session on its own (1.4). The local database keeps one hour, so that testing from `/docs` does not need a new token so often.

### 2. Where each part lives

| File | Content |
| --- | --- |
| `application/access.py` | The `Sessions` port (`user_of(token) -> UUID`), its errors, and `Access`, which allows only the configured user |
| `adapters/outbound/supabase_sessions.py` | `SupabaseSessions`: public keys and verification; the only file that imports `jwt` |
| `adapters/inbound/http.py` | Reads the header and turns each error into a status |
| `main.py` | Creates `Access(SupabaseSessions(url), user_id)` and passes it to `create_app` |

The requirements ask for ports only where something may change. This one is justified by the direction of the dependencies: without it, `http.py` would import the errors of an outbound adapter, and its tests would need real signatures. "Only this user" is a rule of the application, so it is tested without HTTP or cryptography.

`jwt` joins the packages that `test_architecture.py` forbids in `application/`.

| Error of `access.py` | Status | Detail |
| --- | --- | --- |
| No token, or `InvalidSessionError` | 401, with `WWW-Authenticate: Bearer` | `Not authenticated` |
| `ForbiddenUserError` | 403 | `Not allowed` |
| `SessionsUnavailableError` | 503 | `The session cannot be checked` |

### 3. What is verified

`jwt.decode` with everything fixed by the code and nothing taken from the token:

- `algorithms=["ES256"]`, the default of Supabase. Trusting the `alg` of the token would allow `none`, or using the public key as if it were a shared secret.
- `issuer` equal to `<SUPABASE_URL>/auth/v1`, without a duplicated slash, and `audience="authenticated"`.
- `require=["exp", "sub"]`, because a claim that is missing is not checked otherwise. `sub` must be a UUID.
- `leeway=10` seconds. A token used right after signing in could otherwise be rejected if the clock of the API is slightly behind.

### 4. Public keys

`PyJWKClient` downloads and stores them. One instance lives as long as the process, with a cache of 300 seconds, below the limit of 10 minutes that Supabase recommends, and a timeout of 5 seconds. An unknown key identifier refreshes the keys, at most once every 30 seconds, so invented tokens cannot cause a request each.

The two kinds of failure must not be confused, and the library uses one base class for both:

1. Obtain the keys. Any failure, including an answer that is not valid or has no keys, is `SessionsUnavailableError`.
2. Find the key of the token. A connection failure is also `SessionsUnavailableError`; an unknown or missing identifier is `InvalidSessionError`.

A project that signs with a shared secret publishes no keys, so every request would get a 503, with the kind of error in the log.

The log only gets the name of the exception, because the messages of the library include the address or the key identifier.

### 5. A private router instead of a check in each endpoint

`/health` is registered in the application and the rest in an `APIRouter` whose dependency runs the check. A test goes through the endpoints of the application and calls each one without a token: all of them must answer 401, except a list that only contains `GET /health`. It uses `iter_route_contexts`, because `app.routes` does not list the endpoints of an included router. Another test adds an open endpoint and checks that it is detected.

`HTTPBearer(auto_error=False)` reads the header and adds the "Authorize" button to `/docs`. With `auto_error`, the response would be written by FastAPI and not by the table above.

Alternative: a middleware, closed by default. It runs before the body is read, but needs its own list of open addresses, including the documentation, and does not add the button.

Tested with FastAPI 0.168.4: a body that is not valid JSON gets a 422 before the check runs, while one with missing fields gets the 401. It runs no code of the application and reveals nothing, so it is accepted.

### 6. Credentials

- **Local**: `supabase/seed.sql` gives the invented user a password with `crypt`, a confirmed email and its row in `auth.identities`, which signing in needs. It updates what already exists instead of skipping it, so it can run again without a reset. The CLI runs it when the database is created; in an existing one, the user pastes it in the SQL editor of the local dashboard. The password is public on purpose: it only opens a database with invented data.
- **Hosted**: the user sets a long, unique password in the dashboard, stored in a password manager and never in the repository or the conversation.

### 7. A command to obtain a token

`/docs` needs a token and there is no login screen until 1.4. `api/get_token.py` asks for the email and the password (with `getpass`, which does not show it), calls `POST /auth/v1/token?grant_type=password` and prints only the access token.

It reads `Settings`, so it uses the same project as the API without more variables, and sends the secret key in `apikey`. It is the third entry point that reads the configuration, after `main.py` and `evals/run.py`, and that is recorded in `docs/decisions.md`.

Alternative: a `curl` in the README. The password would stay in the history of the terminal, and the command differs between PowerShell and Bash.

### 8. The database stays closed

Until now nobody could have a session, so the access rules were only tested with a simulated one. From this phase real tokens exist, and Supabase accepts them directly in its data service, without going through the API. What stops them:

| Door | Protection |
| --- | --- |
| Public key, with or without a real token | No grants for `anon` and `authenticated`, and RLS behind them |
| Creating an account | Sign-up disabled |
| Another account | 403 in the API, and no grants in the database |
| Secret key, which ignores RLS | Only in the environment of the API; never in the web app, the log or the repository |
| Local ports, open to the network | Firewall rule of the README, needed before the seed has a public password |

There are no changes in the tables. The database test signs in for real and tries to read, create, change and delete directly in both tables; the user repeats the reading in the hosted project.

`seed.sql` must never run in the hosted project, where it would create an account with a public password. Its first line says so, `db push` is used without `--include-seed`, and the final check lists the users. Even then, that account would get a 403 and no table.

### 9. Tests

- `Access`: with a fake `Sessions`.
- HTTP: with a fake `Sessions`, checking status, body, header and that the model and the history are not used.
- `SupabaseSessions`: with keys created in the test and a simulated download. One test per scenario of `specs/access-control/spec.md`, each starting from a token that is accepted and changing one thing, so that it fails for the expected reason.
- Database tests (`--database`): two real users sign in to the local Supabase; the token of one is accepted, the other gets a 403, and neither reaches the tables directly. It is the only test that shows that the algorithm, issuer and audience are the real ones.

## Risks / Trade-offs

- [A stolen token works until it expires] → 15 minutes at most in the hosted project, HTTPS outside the local machine, never in the log, and Vercel Authentication as a second barrier in 1.7.
- [`SUPABASE_URL` with `localhost` while the tokens say `127.0.0.1`] → they do not match and everything is a 401. The example already uses `127.0.0.1`, and the README explains it.
- [`seed.sql` writes in internal tables of Supabase, which can change with the version of the CLI] → the version is fixed, and signing in with that user is checked by hand.
- [Someone tries many passwords] → Supabase limits the attempts and the password is long. Sign-up stays disabled.
- [`cryptography` is a large compiled package] → it is the standard one and has versions ready for Windows and Linux. Its size on Vercel is checked in 1.7.

## Migration Plan

1. Local: the user checks the firewall rule and runs the new seed in the local dashboard, which keeps the data.
2. Implement and test with the local database.
3. Hosted: the user checks the signing key, the disabled sign-up, the list of users and the password, and sets the 15 minutes; then a test with the variables of the hosted project set only for that terminal.

To go back, revert the commit. There are no migrations, and the API must then return to running only locally with invented data.
