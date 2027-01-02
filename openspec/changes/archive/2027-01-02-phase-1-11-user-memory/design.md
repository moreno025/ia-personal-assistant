# Design

## Context

- `Chat.reply` (`api/application/chat.py`) sends `Instructions(fixed, current)` and the last 20 messages. The adapter puts a cache mark after the fixed block and another one on the conversation. The current block changes every minute, because it has the time.
- A message makes about 2.5 requests to the model on average, and 30 messages per day were estimated at about 8 USD per month. That figure is from 1.2, when the tools and the fixed instructions had 2246 tokens; decision 3 has the corrected one. The limit is 10 EUR.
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

### 3. Read on demand, with a count in every message

`view_memories` returns all the memories. The current block, which changes with each message, only has a line such as "You remember about the user: 5 tastes, 2 concerns". It takes some 20 tokens and tells the model that there is something to read.

The first version sent all of them with each message, in their own cached block. It was built and measured, and the user changed it because of the result:

Measured on January 2, 2027 with the real model, 50 invented memories of 200 characters, 18 earlier messages and two messages two minutes apart:

| Message | Requests | Input tokens | Read from the cache | Written to it | Output tokens | USD |
| --- | --- | --- | --- | --- | --- | --- |
| First | 1 | 12421 | 6682 | 5735 | 352 | 0.019 |
| Second | 1 | 12551 | 11375 | 1172 | 274 | 0.007 |

The second message read the memories from the cache, but the full list takes 4691 tokens, a third more than estimated. With the same 30 messages per day and 2.5 requests each, what that version added per month was:

| Part | Tokens | USD per month, always cached | USD per month, never cached between messages |
| --- | --- | --- | --- |
| 50 memories of 200 characters | 4691 | 1.1 | 11.2 |
| 50 memories of 80 characters, in proportion | 1900 | 0.4 | 4.5 |
| New tools and rules | 1100 | 0.2 | 2.6 |

Both messages were answered with a question, in one request, so the 2.5 requests are still the previous measurement.

Reading on demand, three times per day, a full list of long memories adds about 1.4 USD per month, and the tools and rules the same as before.

Corrected on January 2, 2027: the first costs of this document counted the cache reads at 0.20 USD per million tokens, and Sonnet 5.6 costs 0.10. The tables already have the right price. The total also started from the 8 USD of 1.2, but the tools and the fixed instructions have grown from 2246 to about 6900 tokens since then. Estimated again, with 30 messages per day in 8 moments of the day and 2.5 requests each:

| Part | USD per month |
| --- | --- |
| Tools and fixed instructions | 5.5 |
| Replies | 2.6 |
| Date, new message and tool results | 1.9 |
| Last 20 messages | 1.6 |
| Total without reading memories | 11.6 |
| Reading a full list on demand | 1.4 |
| Total | 13.0 |

Sending the full list with each message would be about 15.4 USD with the same use, so the decision does not change. With 30 messages per day the limit of 10 EUR would be exceeded, but the cost depends on the use: about 10 messages per day, in 3 moments, are some 4 USD. A cache of one hour was discarded for now: its writes cost 1.6 times more, so it needs about 40% fewer of them.

What is lost: the assistant does not take the memories into account on its own, for example when the user asks to note a dinner in a restaurant that they would not like. The user accepts it. If the model does not think of reading them when it should, the evals show it.

`ToolContext.seen` already forces the model to compare a new task with the ones of its day. The same sets are used here: saving, correcting or deleting is rejected until the memories were sent in a previous request of the same message, and the rejection includes them, so a model that forgets to read loses only one request. The code still reads the table in each message, for the count and the confirmations.

Alternatives: RAG adds a provider and can miss the one that matters, for a list that fits whole. An index with a title for each memory would take almost the same as the memories, which are one sentence.

### 4. Short numbers instead of identifiers

The model sees each memory with a number, in the order in which they were created, grouped by kind. A UUID would take more than half of the tokens of a short memory. `ToolContext` keeps the list read at the start of the message and translates the number, so it cannot point to another memory halfway. One created in the same message takes the next number, and the number of a deleted one is not used again in that message.

### 5. Three tools

| Tool | Arguments |
| --- | --- |
| `view_memories` | None |
| `save_memory` | `kind`, `content`, `reason` or null, `delicate`, `replaces`: number of the memory that it corrects, or null |
| `delete_memory` | `number` |

Correcting is the same tool with `replaces`, because the decision is one: new, or a new version of something. Each result has the memory as it is now and reminds the model to announce it, because what it read before has the old one.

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
| New cases, 5 times | 70 | 510702 | 415955 | 94527 | 7235 | 0.35 |
| All the cases | 77 | 562143 | 535433 | 26480 | 7866 | 0.20 |

The tools and the fixed instructions went from about 5600 to 6700 tokens. It is more than the hundreds that were estimated, but they are usually read from the cache.

On January 2, 2027 two more cases were added, 40 in total: ideas that must read the memories, and the agenda of tomorrow, which must not. With the real model, the ten cases of memories passed 5 times out of 5, and the 40 cases passed once. In that last run, only seven cases read the memories.

| Run | Requests | Input tokens | Read from the cache | Written to it | Output tokens | USD |
| --- | --- | --- | --- | --- | --- | --- |
| Cases of memories, 5 times | 119 | 897131 | 721327 | 175466 | 11998 | 0.63 |
| All the cases | 88 | 663259 | 635059 | 27944 | 9056 | 0.22 |

The tools and the fixed instructions have now about 6900 tokens. Sometimes the model reads the memories when there are none, which costs one request and is harmless.

## Risks / Trade-offs

- [The model does not read the memories when it should] → The count reminds it in each message, the description of the tool has the cases and one eval checks it. Before changing anything, the code forces it.
- [The model saves too much, or trivial things] → Every existing case fails if something is saved, the announcement makes it visible and the user can delete it.
- [Delicate data is not recognized as such] → The instruction has examples and two cases check it. It is not a guarantee; the announcement and the panel are the remedy.
- [A deleted memory comes back from the last 20 messages] → An instruction, not a guarantee, until those messages are left behind. If it happens, it is announced.
- [The reply does not announce it] → The result of the tool asks for it and the evals check it. The panel always shows the truth.
- [The cost goes over 10 EUR with much use or a full list] → The list is read only when needed, the real cost is reviewed in February 2027, and the provider has its own limit, which would stop the assistant.
- [A memory contains something that looks like an order] → The instructions say that it is data, and no tool skips its confirmation because of it.
- [One more read before each reply] → It is a small list by its primary key. If it fails, the message ends as unavailable: replying without knowing the user would look like having forgotten them.

## Migration Plan

1. The user applies the migration to the local database and it is tested there.
2. The user applies it to the hosted database before merging. The published version ignores the new table, and the new column has a default value.
3. To go back, the previous version of the code is enough.
