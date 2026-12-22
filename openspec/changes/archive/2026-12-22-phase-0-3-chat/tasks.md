# Tasks

## 1. Dependency and boundaries

- [x] 1.1 Add `anthropic` with `uv add`; verify that `uv sync --locked --project api` succeeds
- [x] 1.2 Forbid `application/` from importing `anthropic` and `fastapi` in `api/tests/test_architecture.py`; verify with a new sample case for each one

## 2. Use case

- [x] 2.1 Create `api/application/chat.py` with the `ChatModel` port, `ModelReply`, the two errors and the `Chat` use case with its instructions; verify with a fake model that it returns the reply, sends the instructions apart from the message, and sends a second message without the first
- [x] 2.2 Raise `IncompleteReplyError` when the reply is not complete or has no text, and log the tokens in every case; verify with tests that the log contains the tokens and not the message or the reply

## 3. Model adapter

- [x] 3.1 Create `api/adapters/outbound/anthropic_model.py` with the settings of the design; verify with a simulated connection the model, instructions, message, `max_tokens` and `effort` that are sent, that reasoning blocks are ignored, and that `ANTHROPIC_BASE_URL` does not change the address
- [x] 3.2 Translate the stop reason; verify with tests that only `end_turn` is complete, and that `refusal` and `max_tokens` are not
- [x] 3.3 Translate the SDK errors into `ModelUnavailableError` and log their cause; verify with tests a connection failure, a timeout, a 401, a spending limit and a repeated 500 with two attempts in total, and that the key is not in the log

## 4. Endpoint

- [x] 4.1 Add `POST /chat` to `create_app`, which now receives the use case; verify with a fake model the status 200 and the exact body
- [x] 4.2 Validate the message; verify with tests that a missing, blank or 4001-character message returns 422 without calling the model, and that 4000 characters are accepted
- [x] 4.3 Translate the application errors into 503 and 502; verify with tests the status, the generic text and that there is no `reply`

## 5. Configuration and startup

- [x] 5.1 Add `ANTHROPIC_API_KEY` and `CHAT_MODEL` to `api/config.py` and `api/.env.example`; verify with tests that each one is rejected when missing or empty, that the key is hidden when printing the configuration, and that the example has every variable, fails with the key empty and is valid once filled in
- [x] 5.2 Connect the adapter, the use case and the logs in `api/main.py`; verify that the startup tests pass with a fake key and that `CHAT_MODEL` reaches the adapter
- [x] 5.3 Explain in `README.md` the new variables, how to create the key, set the limit of 10 USD per month and try the chat from `/docs`; verify that the documented commands work as written
- [x] 5.4 Record the provider in `docs/decisions.md` and mark it as decided in `docs/requirements.md`; verify that both name Claude Sonnet 5.6

## 6. Final check

- [x] 6.1 Run the single check command without `api/.env` and without the variables, as in GitHub Actions; verify that it passes without network calls to the provider
- [x] 6.2 Run `openspec validate --all --strict`; verify that it finishes without errors
- [x] 6.3 With the key and the spending limit set by the user, send a message from `/docs`; verify that it replies in Spanish and that the log shows the tokens and not the conversation

## Workflow follow-up

- Update the memory files, archive this change and commit.
