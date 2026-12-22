# Tasks

The user runs every command that changes a database or signs in to the hosted project.

## 1. Preparation

- [x] 1.1 With the local database running, check the public keys and a token of an invented user; verify that the algorithm is ES256, the issuer is `http://127.0.0.1:55321/auth/v1` and the audience `authenticated`, and update `design.md` with the result
- [x] 1.2 Add `pyjwt[crypto]` with `uv add`; verify that the check command passes and that `uv.lock` only adds the expected packages

## 2. Who is allowed

- [x] 2.1 Create `application/access.py` with the `Sessions` port, its errors and `Access`; verify with a fake `Sessions` the authorized user, another user, an invalid session and sessions that cannot be checked
- [x] 2.2 Forbid `jwt` in `application/` in `test_architecture.py`; verify that its new example is detected

## 3. Verifying tokens

- [x] 3.1 Create `adapters/outbound/supabase_sessions.py` with the checks of the design; verify with keys created in the test a valid token, expired, within the margin, changed, another issuer, another audience, no signature, shared secret, no `sub`, no `exp`, a `sub` that is not a UUID and text that is not a token
- [x] 3.2 Separate the failures of the keys from those of the token; verify with a simulated download no connection, an answer that is not JSON, no keys, a short interruption with stored keys, a new signing key, and that several unknown identifiers cause one extra download at most
- [x] 3.3 Write only the kind of rejection to the log; verify with tests that it never contains the token, the user, the address or the key identifier

## 4. Protecting the endpoints

- [x] 4.1 Move `/chat` to a private router that uses `Access`, and connect it in `main.py`; verify with tests the statuses, bodies and header of the design, that neither the model nor the history is used after a rejection, and that `/health` answers without a session
- [x] 4.2 Add the test that calls every endpoint without a token; verify that it fails and names the endpoint when a temporary one is left open, and then remove it
- [x] 4.3 Adapt the tests of `test_http.py` and `test_main.py` to send a session; verify that they all pass and that the log test also covers the token
- [x] 4.4 Record in `docs/decisions.md` the verification in the API, email and password as the login method and the open `/health`; verify that they agree with the specs

## 5. Signing in locally

- [x] 5.1 The user checks that the firewall rule of the README is active; verify that it blocks ports 55320 to 55323
- [x] 5.2 Give the invented user a password in `supabase/seed.sql`, in a way that can be repeated; after the user runs it twice in the local dashboard, verify that signing in returns a token with the identifier of `api/.env.example` and that the previous tasks are still there
- [x] 5.3 Create `api/get_token.py`; verify with a simulated connection the request, wrong credentials, no connection, and that no error contains the password or the key
- [x] 5.4 Add the database test with two real users; verify that `check.py --database` passes, that one is accepted and the other gets a 403
- [x] 5.5 Add the database test that uses a real token directly in Supabase; verify that reading, creating, changing and deleting are rejected in `tasks` and `messages`, and that sign-up is rejected
- [x] 5.6 Update `README.md` (how to obtain a token and use it in `/docs`, the role of `USER_ID`, hosted database and current status) and record the new entry point in `docs/decisions.md`; verify that the commands work as written

## 6. Final check

- [x] 6.1 Run the check command with and without `--database`, and `openspec validate --all --strict`; verify that everything passes
- [x] 6.2 From `/docs`, with the local database: send a message without a token, with a changed one and with a valid one; verify 401, 401 and a reply, and that the log has nothing private
- [x] 6.3 The user checks in the hosted project that the signing key is ES256, that sign-up is disabled, that there is only one account and that it has a long, unique password, and sets the duration of the tokens to 900 seconds; verify that its public keys address returns an ES256 key and that the security advisors report no problem
- [x] 6.4 With the variables of the hosted project set only for this test, the user obtains a token and sends an invented message; verify that it is answered, that the token lasts 15 minutes, that a local token gets a 401, and that the hosted token cannot read the tables directly

## Workflow follow-up

- Update the memory files, archive this change and commit.
