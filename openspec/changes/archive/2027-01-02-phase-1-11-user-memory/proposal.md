# Proposal

## Why

The assistant only knows the last 20 messages, so the user has to repeat who they are, what they like and why they wanted to do something. Phase 1.11 lets it remember that, always telling the user and leaving them in control. The goals of stage 2 will build on it.

## What Changes

- The assistant saves on its own the tastes and concerns of the user, and what they want to do some day, such as a trip or a new hobby, with the reason in their own words. The reply always says so: "Me apunto que…".
- A wish without a date is remembered, and is not turned into a task of this week.
- Health, money and data about other people are only saved if the user agrees in the next message.
- Something already known is not saved again. A new detail or a clear change corrects what was remembered, and the reply says so. If it is not clear, the assistant asks or changes nothing.
- What is remembered is read only when it is needed: when the user asks for ideas or advice, asks what is remembered, or something is going to be saved, corrected or deleted. In the other messages, the model only knows how many memories there are. The user decided it on January 2, 2027, after measuring the cost of sending all of them each time.
- There can be 50 memories of 200 characters each, including the reason. When they are full, the assistant saves nothing, says so and proposes what to delete or join. It never forgets on its own.
- The user can ask the assistant to correct or delete a memory. Deleting needs a confirmation in the next message, like tasks.
- New tab in the settings panel with everything that is remembered, to see, correct and delete it.
- Deleting a memory removes its row from the database. The chat is not changed: the app says so, and the assistant is told not to save it again from old messages.
- New endpoints in the API: `GET /memories`, `PATCH /memories/{id}` and `DELETE /memories/{id}`.
- The evals can be up to 40 instead of 30.

Out of scope:

- RAG, embeddings or a vector database (RF12).
- Messages on its own initiative, and using the memories in the nightly review.
- Goals, deadlines, progress and recalling a reason when the user slows down (stage 2, RF7 and RF15).
- Creating memories from the panel, searching or exporting them, and keeping previous versions.
- Deleting or editing messages of the chat.
- Extracting memories from conversations that already exist.

## Capabilities

### New Capabilities

- `user-memory`: what the assistant remembers of the user, when it saves, corrects, uses and deletes it, and its limits.
- `web-memory`: the tab where the user sees, corrects and deletes what is remembered.

### Modified Capabilities

- `chat`: a failure also tells whether a memory was changed, the log never contains memories and they are needed to reply.
- `web-settings`: the panel has two tabs.
- `assistant-evals`: up to 40 evals, which can also check the memories.

## Impact

- API: new domain rules, use case, port with two adapters, three tools and a router; the chat, the registry of tools, the history and the evals.
- Web app: the settings panel, a new tab with its client, and its routes to the API.
- Database: one migration with the table `memories` and one column in `messages`. It does not change existing data.
- No new dependencies, environment variables or paid services.
- Cost: reading the memories takes one more request and up to 4700 tokens, only in the messages that need them. See the estimate in `design.md`.
- Documentation: `README.md`, `docs/requirements.md`, `docs/decisions.md`, `docs/structure.md` and the skill `new-tool`.
