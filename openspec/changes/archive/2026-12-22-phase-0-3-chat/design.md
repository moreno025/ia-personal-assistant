# Design

## Context

`create_app` receives what it needs from `main.py`, the only file that reads the configuration. `application/` is still empty, so this change adds the first use case and the first port. See `proposal.md` for the motivation.

The approach was tried in a temporary project with Python 3.13, `anthropic` 2.24 and a simulated connection, without a key or cost: replies, refusals, 400 and 401 errors, connection failures and strict `mypy`. A real call has not been made yet.

## Goals / Non-Goals

**Goals:**

- Keep the provider in one file.
- Test everything except the real reply without network or cost.

**Non-Goals:**

- Supporting several providers at once.
- Designing now the port for tools (1.1), history (1.2) or streaming (1.4). It will grow when they arrive.

## Decisions

### 1. Anthropic with Claude Sonnet 5.6

Estimate for a finished assistant: 30 messages per day, each with 4000 input tokens (instructions, tools and history) and 500 output tokens, without caching. Prices of December 2026, in USD per million tokens.

| Model | Input / output | Per month |
| --- | --- | --- |
| Claude Sonnet 5.6 | 2 / 10 | about 12 USD |
| Claude Haiku 5.5 | 0.10 / 0.50 | about 0.60 USD |
| OpenAI gpt-6.2-sol | 2 / 10 | about 12 USD |
| OpenAI gpt-6-luna | 0.10 / 0.50 | about 0.60 USD |
| Gemini 3.8 Flash, from January 2027 | 1.50 / 7.50 | about 9 USD |

The user chose Sonnet, the proposal in the requirements. In this phase there is no history, so the cost is a few cents. With the full use above it would be around the limit; prompt caching, or `CHAT_MODEL=claude-haiku-5-5`, reduces it. The free plan of Gemini was discarded because Google uses its content to improve its products.

### 2. One use case and one port

```text
http.py  ->  application/chat.py  <-  anthropic_model.py
             Chat (use case)
             ChatModel (port)
```

`application/chat.py` contains:

- `ChatModel`, a `Protocol` with `generate(instructions, message) -> ModelReply`.
- `ModelReply`, a frozen dataclass with the text, whether it is complete, and the input and output tokens.
- `ModelUnavailableError` and `IncompleteReplyError`.
- `Chat`, which adds the instructions, calls the port, logs the tokens and rejects incomplete replies.

The adapter translates provider terms; the use case decides what counts as a reply. The instructions live in the use case because they define the assistant, not the provider. `domain/` stays empty: there is no business rule yet.

Alternative: calling the SDK from the endpoint, shorter, but every test would need to simulate Anthropic and changing provider would touch the endpoint. A `Protocol` is preferred to an abstract class because the adapter and the test doubles do not need to inherit from it.

### 3. The official `anthropic` SDK

It handles types, errors, timeouts and retries. Alternative: plain HTTP requests, with one dependency less and all that work by hand. LangChain and similar libraries add a second abstraction on top of our port.

### 4. Settings of each request

| Setting | Value | Reason |
| --- | --- | --- |
| `max_tokens` | 4096 | Includes the model's internal reasoning. Limits the output of one attempt to about 0.04 USD |
| `effort` | `low` | Enough for conversation, cheaper and faster. Reviewed in 1.1 with tools |
| `timeout` | 60 seconds | The default is 10 minutes |
| `max_retries` | 1 | The default is 2. The wait is about two minutes at worst |

They are constants of the adapter, not environment variables: nobody needs to change them per environment. Sonnet 5.6 always reasons before replying, so the adapter picks the blocks of type `text` instead of the first block.

The SDK also offers an automatic second model after a refusal. It is not used: it is a beta feature, and refusals should be rare in this use.

### 5. Only an ended turn is a reply

The reply is complete only if the stop reason is `end_turn` and there is text. Refusals, length limits and any reason added in the future become 502. Alternative: returning the unfinished text with a flag; every client would have to remember to check it.

### 6. Two errors, 503 and 502

503 means that there was no response from the model; 502, that the response is not usable. The endpoint translates the two application errors with a short fixed text. The adapter logs the error type, the status, the request identifier and the message of the provider, which is what explains a spending limit. Provider 4xx errors are not passed on: a 401 would look as if the user had to log in.

### 7. The endpoint is a normal function, not `async`

FastAPI runs normal functions in separate threads, so waiting for the model does not block `/health`. Alternative: `async def` with the asynchronous client, which makes sense when streaming arrives in 1.4.

### 8. Configuration

- `ANTHROPIC_API_KEY` is a `SecretStr`: printing the configuration shows asterisks. `main.py` reveals it only to build the adapter.
- `CHAT_MODEL` is required, like the rest, and `.env.example` contains `claude-sonnet-5-6`. It is not called `ANTHROPIC_MODEL` because other Anthropic tools read that name.
- The key is empty in the example. A fake value would let the API start and fail later, in the first message.
- The adapter passes the address of the provider explicitly. Without it, the SDK reads `ANTHROPIC_BASE_URL` from the environment and would send the key there, as the temporary project confirmed.

### 9. Logs

`main.py` enables the `INFO` level with the standard `logging` module; without it, the tokens would not be shown. Only numbers, types and provider errors are logged. The debug level of the SDK is not enabled because it can print the conversation.

### 10. `application/` must not import `anthropic` or `fastapi`

Both are added to the forbidden imports of the architecture test. Without this, importing the SDK in the use case would pass unnoticed.

## Risks / Trade-offs

- [`/chat` costs money and has no authentication until 1.3] → it only listens on `127.0.0.1` until the deployment in 1.7, and the spending limit with the provider caps the damage.
- [Our code does not enforce the 10 EUR] → the limit is set in the provider's console, in USD: 10 USD stays below 10 EUR while the euro is worth more than the dollar. Taxes can be added to the bill.
- [A retry after a timeout can be charged twice] → one retry at most and `max_tokens` on each attempt.
- [An error message from the provider could quote part of the request] → only the provider's message is logged, never the body of the request.
- [The simulated tests do not prove that the key, the model name or the settings are accepted] → the last task is a real message from `/docs`.
- [A key defined in the user's system takes precedence over `api/.env`] → `README.md` says to define it only in `api/.env`.
