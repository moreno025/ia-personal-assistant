# Design

## Context

- `Chat.reply` (`api/application/chat.py`) sends `Instructions(fixed, current)` and the last 20 messages. The adapter puts a cache mark after the fixed block and another one on the conversation. The current block changes every minute, because it has the time.
- A message makes about 2.5 requests to the model on average, and 30 messages per day cost about 8 USD per month. The limit is 10 EUR.
- `messages.deletion_requests` keeps the tasks that a reply asked to delete, so that only the next message can confirm them. `awaits_deletion` shows the two buttons in the web app.
- `service_role` can only read and insert `messages`.
- The settings panel is one `<dialog>` without tabs, and there are already 30 evals, the maximum.

See `proposal.md` for the motivation and `specs/` for the behavior. The user decided on January 1, 2027: save without asking but always announce it, ask first for delicate data, no initiative, real deletion, the chat is not touched, a limit of 50 that never forgets on its own, and correcting instead of duplicating.

## Goals / Non-Goals

**Goals:**

- One set of rules for the conversation and the panel.
- The code guarantees what can be lost or exposed: the limit, the confirmation, the permission and the real deletion.
- The memories add as little cost as possible to each message.

**Non-Goals:**

- Guaranteeing in code what only the model can judge: what is worth remembering, what is delicate, what repeats another memory and the announcement. They are instructions, checked with evals.

## Decisions

### 1. The table

```sql
memories (
  id          uuid,
  user_id     uuid,
  created_at  timestamptz,
  updated_at  timestamptz,
  kind        text  check (taste, concern, wish, about),
  content     text,
  reason      text null,
  primary key (user_id, id)
)
```

`about` is for facts that fit in no other kind, such as an allergy that the user agreed to save. The initial data model had a `source`; it is left out because memories only come from the conversation. The `goals` of stage 2 get their own table: a wish is only a text, without a deadline or progress.

`service_role` gets `select`, `insert`, `delete` and `update` of only `kind`, `content`, `reason` and `updated_at`. The limits of the text and the number live in `domain/`, like the other business limits.

### 2. Rules and use case

- `domain/memory.py`: the kinds, the immutable `Memory`, the limit of 200 characters for the text and the reason together, and the comparison of texts without capital letters or repeated spaces.
- `application/memories.py`: the port `MemoryRepository` and the use case `Memories` (`all`, `add`, `correct`, `delete`), shared by the chat, the tools and the endpoints.

The port has `add` and `replace` apart, instead of one `save` as in the tasks. An upsert would create again a memory that was deleted in another device. `replace` updates only an existing row and tells whether it found it.

Two messages at the same instant could leave 51 memories. With one user it is harmless, and avoiding it needs a function in the database.

### 3. All the memories in every message, in their own cached block

`Instructions` gets a third part, `lasting`, empty by default, so the nightly review does not change. The adapter sends it between the other two, with its own cache mark:

```text
tools + fixed instructions   <- mark 1, changes with a new version
memories                     <- mark 2, changes when something is noted
dates, settings, waiting     <- changes every minute
conversation                 <- mark 3
```

Inside the current block, the memories would be written to the cache again with each message. With their own mark, two close messages share them.

Alternatives: a tool to look the memories up costs one more request and the model may not think of using it; RAG adds a provider and can miss the one that matters, for a list that fits whole.

Estimate with the prices of `phase-0-3-chat` (2 USD per million input tokens), 30 messages per day and 2.5 requests each. Writing to the cache costs 1.25 times and reading 0.1:

| Full list | Tokens | USD per month, always cached | USD per month, never cached between messages |
| --- | --- | --- | --- |
| 50 usual memories (about 40 tokens) | 2000 | 0.9 | 5 |
| 50 of 200 characters (about 70 tokens) | 3500 | 1.6 | 9 |

The reality is in between, and the list starts empty. The tools and rules add some hundred cached tokens. The last tasks measure it with a full list; if the total does not fit, the user decides between a lower limit and another one for the month.

### 4. Short numbers instead of identifiers

The model sees each memory with a number, in the order in which they were created, grouped by kind. A UUID would take more than half of the tokens of a short memory. `ToolContext` keeps the list read at the start of the message and translates the number, so it cannot point to another memory halfway. One created in the same message takes the next number, and the number of a deleted one is not used again in that message.

### 5. Two tools

| Tool | Arguments |
| --- | --- |
| `save_memory` | `kind`, `content`, `reason` or null, `delicate`, `replaces`: number of the memory that it corrects, or null |
| `delete_memory` | `number` |

Correcting is the same tool with `replaces`, because the decision is one: new, or a new version of something. There is no tool to read them. Each result has the memory as it is now and reminds the model to announce it, because the block of that message still has the old list.

Joining two memories when the list is full is correcting one and deleting the other, which needs its confirmation. So nothing is lost if the user does not confirm.

### 6. Permission for delicate data

`delicate` is decided by the model. If it is true and the previous reply did not ask, the code rejects the call, tells the model to ask, and the reply is stored with `messages.asks_to_remember` set to true. In the next message, and only in it, a delicate memory is accepted.

The column has no text. Storing the proposed memory, as is done with a plan, would leave a hidden copy that deleting the memory does not remove. In exchange, the code does not check that what is saved is what was asked: the model writes it again from the conversation, and the announcement shows it.

### 7. Deleting reuses the confirmation of the tasks

`delete_memory` adds the UUID to `deletion_requests`, and `describe_confirmable` looks for each one among the tasks and the memories. It gives the survival to a restart, the expiry and the two buttons of the web app without another column. An identifier that is in neither is ignored, as now.

### 8. The chat is not touched

The fixed instructions say: save only from the new message, or after the user agrees; do not save again something of previous messages that is not in the list, because the user may have deleted it; after deleting, say that it is still written in the chat. Deleting the messages was discarded: they can talk about more things and the same fact can be in others, so it would promise more than it does.

### 9. Wishes and tasks

Today, something without a day is a task of this week. The rule in the instructions becomes: what the user has to do or asks to note is a task; what they would like to do some day is a memory. If they later choose a day, the task is created and the memory stays.

### 10. Endpoints and panel

`adapters/inbound/http_memories.py` follows `http_settings.py`, in the private group. `PATCH` forbids unknown fields; a null `reason` removes it. A 422 has a code (`blank`, `too_long`, `repeated`) that the page translates. The filter of `main.py` that hides the identifier of a task in the access log also covers `/memories/`.

In the web app:

- `app/api/memories/route.ts` and `app/api/memories/[id]/route.ts` use `forwardToApi` and `forwardChange`. `isRejection` learns the new codes.
- `lib/memories/` has the types, the client and the reducer, like `lib/settings/`.
- `components/settings.tsx` gets the two tabs, and `components/memories.tsx` the list and the form. Changing the tab removes the other one, so each one loads when it is shown.
- `DeleteConfirmation` takes its question from outside, to add what stays in the chat.

### 11. Evals

`Case` gets the memories before the phrase and the expected ones, which by default are the same: every existing case also checks that nothing is remembered by mistake. Eight new cases, 38 in total: a taste in passing, a wish with its reason that is not a task, delicate data, its permission, something already known, a clear change, a passing mood, and deleting with its question. The limit goes up to 40.

Result on January 1, 2027, with the real model: the eight new cases passed 5 times out of 5, and the 38 cases passed once.

| Run | Requests | Input tokens | Read from the cache | Written to it | Output tokens | USD |
| --- | --- | --- | --- | --- | --- | --- |
| New cases, 5 times | 70 | 510702 | 415955 | 94527 | 7235 | 0.39 |
| All the cases | 77 | 562143 | 535433 | 26480 | 7866 | 0.25 |

The tools and the fixed instructions went from about 5600 to 6700 tokens. It is more than the hundreds that were estimated, but they are usually read from the cache.

## Risks / Trade-offs

- [The model saves too much, or trivial things] → Every existing case fails if something is saved, the announcement makes it visible and the user can delete it.
- [Delicate data is not recognized as such] → The instruction has examples and two cases check it. It is not a guarantee; the announcement and the panel are the remedy.
- [A deleted memory comes back from the last 20 messages] → An instruction, not a guarantee, until those messages are left behind. If it happens, it is announced.
- [The reply does not announce it] → The result of the tool asks for it and the evals check it. The panel always shows the truth.
- [The cost goes over 10 EUR with a full list] → It is measured before publishing, and the provider has its own limit, which would stop the assistant.
- [A memory contains something that looks like an order] → The block says that it is data, and no tool skips its confirmation because of it.
- [One more read before each reply] → It is a small list by its primary key. If it fails, the message ends as unavailable: replying without knowing the user would look like having forgotten them.

## Migration Plan

1. The user applies the migration to the local database and it is tested there.
2. The user applies it to the hosted database before merging. The published version ignores the new table, and the new column has a default value.
3. To go back, the previous version of the code is enough.
