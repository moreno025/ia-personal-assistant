# Proposal

## Why

The API runs and reads its configuration, but it cannot converse yet. Connecting the model now, behind our own interface, proves the central piece of the assistant before adding tools, data and a web page.

## What Changes

- `POST /chat`: receives a message and returns the complete reply of the model as JSON.
- The provider is decided: Anthropic, with Claude Sonnet 5.6. It costs 2 USD per million input tokens and 10 USD per million output tokens (December 2026).
- The application only knows an interface of its own for the model, so the provider can change without touching the use case.
- Provisional instructions for the model: reply in Spanish unless asked otherwise, be brief and be honest. The personality is decided in phase 3.3.
- If the model fails, refuses or does not finish, the API answers with a clear error and never with an invented or partial reply.
- The tokens of each request are written to the log, without the content of the conversation.
- Two new required variables: `ANTHROPIC_API_KEY` and `CHAT_MODEL`. **BREAKING** for local setup: `api/.env` needs both, and copying `api/.env.example` is no longer enough because the key must be filled in.
- `README.md` explains how to get the key, set the monthly spending limit with the provider and try the chat from `/docs`.

Out of scope: tools (1.1), history and memory between messages (1.2), storing the tokens in the database (1.2), authentication (1.3), streaming and the web page (1.4), language and casualness settings (1.6), and deployment (1.7).

## Capabilities

### New Capabilities

- `chat`: how a message is sent to the assistant, what it replies and what happens when the model cannot reply.

### Modified Capabilities

- `api-configuration`: two more required variables, and the example file now leaves secrets empty, so the API does not start until they are filled in.

## Impact

- New files: `api/application/chat.py`, `api/adapters/outbound/anthropic_model.py` and their tests.
- Modified files: `api/config.py`, `api/main.py`, `api/adapters/inbound/http.py`, `api/.env.example`, `api/pyproject.toml`, `api/uv.lock`, the existing tests, `README.md`, `docs/requirements.md` and `docs/decisions.md`.
- New dependency: `anthropic`, the official SDK.
- First paid external service, with a limit of 10 EUR per month. The user creates the account, the key and the limit. The automated tests never call it.
