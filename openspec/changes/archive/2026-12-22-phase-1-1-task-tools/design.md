# Design

## Context

`Chat` makes one request to the model through the `ChatModel` port and accepts only a finished text. `domain/` is empty, there is no storage and nothing knows the current date. See `proposal.md` for the motivation and `specs/` for the behavior.

Checked without network or cost, with `anthropic` 2.24 and Pydantic 2.14: the schemas that Pydantic generates, the values it accepts as a time, and the time zone errors. The documentation of tools and strict schemas for Claude Sonnet 5.6 was also reviewed. No real request with tools has been made yet.

## Goals / Non-Goals

**Goals:**

- Business rules that the dashboard (1.5) can reuse without the model.
- A tool can be added without touching the loop or the Anthropic adapter.
- Replacing the storage in 1.2 changes one adapter and `main.py`.

**Non-Goals:**

- A generic agent framework.
- Prompt caching. It is decided in 1.2, with history and the real token counts of this phase.

## Decisions

### 1. Where each part lives

```text
http.py -> chat.py -> task_tools.py -> tasks.py -> domain/task.py
             |                            |
         ChatModel                  TaskRepository       (ports)
             ^                            ^
     anthropic_model.py            memory_tasks.py       (adapters)
```

| File | Content |
| --- | --- |
| `domain/task.py` | `Task`, an immutable dataclass with its rules, and `InvalidTaskError` |
| `application/tasks.py` | `Tasks` use cases, the `TaskRepository` port, and the rules that need today or other tasks |
| `application/task_tools.py` | The four tools: name, description, arguments, and the translation to and from `Tasks` |
| `application/model.py` | `ChatModel` port and its types, moved out of `chat.py` so that tools and chat share them |
| `application/chat.py` | Instructions, loop and limits |
| `adapters/outbound/memory_tasks.py` | `TaskRepository` with a dictionary |

Alternative: put the rules in the tools, with fewer files, but the dashboard would have to repeat them.

### 2. Our own loop, not the tool runner of the SDK

The SDK can run the loop, but it is a beta feature, it would put the use case inside the adapter, and our limits and the "changes were saved" error need control of each step. The loop in `Chat`:

1. Send the instructions, the tools and the conversation of this message.
2. If the reply is finished and has text, return it.
3. If it asks for tools, run them in order, add all the results together and repeat.
4. Anything else is an `IncompleteReplyError`, without running its calls.

### 3. The port receives a conversation

`generate(instructions, tools, conversation) -> ModelReply`. The conversation is a list of `UserMessage`, `ModelReply` and `ToolResults`. `ModelReply` replaces `complete` with an outcome (`finished`, `tools` or `incomplete`) and adds the tool calls.

The provider requires its own response back unchanged, including its reasoning blocks. `ModelReply` carries it in an opaque field, `provider_content: object`, that only the adapter reads. Alternatives: a port that remembers the conversation, which makes the adapter stateful and complicates the history of 1.2; or rebuilding the blocks from our types, which would lose the reasoning.

The stop reason `tool_use` is `tools`, `end_turn` is `finished` and everything else is `incomplete`. That includes `schema_enforcement_failed`, which Sonnet 5.6 can return with strict tools.

### 4. Pydantic checks the shape, the domain checks the rules

Each tool has a Pydantic model with `extra="forbid"`. Its JSON schema is sent with `strict: true`, so the provider also enforces types. The arguments are validated again on our side, because the provider does not guarantee everything.

- Lengths and ranges live only in the domain. Strict schemas reject `minimum` and `maximum`, and two copies of a rule can drift apart. The descriptions mention the limits.
- Every argument is required and accepts `null` when it can be missing. The documentation warns that the model may invent a required value that the user did not give. That is why `date` accepts `null` in `create_task`, and the use case decides what it means.
- The time is text with the pattern `HH:MM`. The standard `time` format allows a UTC offset, and Pydantic accepts `10:00:00Z`, which would make the time ambiguous.

`InvalidTaskError`, `TaskNotFoundError` and validation errors become error results with a short explanation in English for the model. Any other exception is a bug and is not hidden.

### 5. Local dates, without converting to UTC

A task stores the date and time of the user's calendar. "Dentist at 10" is still at 10 if the clocks change, and a task without time is a day, not an instant. Instants, such as the creation date in 1.2, are stored in UTC. This refines the general rule of the requirements ("dates stored in UTC") and is recorded in `docs/decisions.md`.

### 6. The clock is a parameter

`Tasks` and `Chat` receive `now: Callable[[], datetime]`, which returns the time in the configured zone. `main.py` passes the real one, and tests and evals a fixed one. A function is enough; a `Clock` port would add a class without adding anything.

The instructions contain the current date and a list of the next 14 days with their day of the week, generated by Python. The model looks up "on Friday" instead of calculating it, and each tool result includes the day of the week, so a mistake is visible in the reply. The fixed text goes first and the date last, which keeps caching possible later.

### 7. Move without a time keeps the time

In `move_task`, `null` means "keep it". The alternative, "remove it", would lose the time every time the user only says the day. The time is only removed by moving the task to a week.

### 8. Limits

| Limit | Value | When it is reached |
| --- | --- | --- |
| Tool calls per message | 10 | Error result; the model explains what is left |
| Model requests per message | 6 | `IncompleteReplyError`, 502 |

Both are constants of `chat.py`. The first protects the data and the second the cost: at worst, 6 requests of 4096 output tokens are about 0.25 USD, or twice that with retries. `effort` stays at `low`: every eval passes with it (decision 12).

### 9. Error after a change

Each tool declares whether it changes data. If a message fails after a successful change, the application error carries `changes_saved=True` and the endpoint keeps the status but answers "The assistant failed after saving changes. Check your tasks before trying again". Undoing the changes was discarded: the user did ask for them, and undoing can also fail.

### 10. Tasks in memory

`MemoryTasks` keeps immutable tasks in a dictionary, with UUID identifiers created by the use case. It lives in `adapters/outbound/`, not in `tests/`, because the running API uses it until 1.2; afterwards it remains for tests and evals. Endpoints run in several threads, but each operation replaces one whole task and there is a single user, so no lock is added.

### 11. Time zone

`TIME_ZONE` is required, like the other variables, and the example contains `Europe/Madrid`. It is not called `TZ` because operating systems use that name. The error of Pydantic for an unknown zone repeats the value, so our own validator gives a fixed text. `tzdata` is added because Python on Windows does not find any zone without it.

### 12. Evals

`api/evals/` contains the cases and the runner: `uv run --directory api python -m evals.run`. Each case builds a new `MemoryTasks` with a fixed clock and uses the real `Chat` and `AnthropicModel`. Checks compare the final tasks and the tools used; a title is checked by a word it must contain.

`evals/run.py` reads `Settings`, so it is a second entry point besides `main.py`. `--repeat` runs each case several times and `--only` runs a single one.

The cases cover: task with time, task without time, day of the week with duration, no day, an errand without time, agenda of a day, move only the date, from the week to a day, complete, two matches, deletion, an idea without a request, two tasks in one message, a repeated task, a correction in other words, and the same activity at another time.

Results on December 22, 2026, with `claude-sonnet-5-6` and `effort` at `low`:

| Run | Passed |
| --- | --- |
| First | 13 of 15 |
| Three times each, after correcting an ambiguous phrase and the text about repeated tasks | 44 of 45 |
| Two times each, with the final text | 30 of 30 |
| `same_activity_at_another_time`, ten times, with the final text | 10 of 10 |
| Three times each, after adding tasks for a week and asking for the time (decision 14) | 45 of 45 |

Two failures were the assistant asking whether a second walk was new although the user said "también"; the text returned by `create_task` now covers it. The other was a phrase of the eval with two meanings. A full run costs about 0.23 USD.

The first runs passed with expected results that were not what the user wanted: they were reviewed with the user before the last one.

Alternative: judge the replies with another model. It costs more and would also need checking; the final tasks are enough here.

### 13. Repeated tasks: the code shows them, the model compares

Added after the first real test, where "Mañana tengo dentista" and the same phrase with the time created two tasks.

Only the model can tell that two phrases mean the same, but it cannot compare with tasks that it has not seen, and an instruction to look first can be ignored. `TaskTools.start()` creates a session for each message that remembers which tasks the model has received. `create_task` on a day with unseen pending tasks returns them as an error; asking again is then a deliberate decision.

- What a call shows counts as seen only from the next reply, because the calls of one reply are written before any result.
- Tasks created in the same message count as seen at once. Otherwise, dictating several tasks for one day would need one request for each.
- The cost is one more request, only when the day already has tasks.
- `Tasks` also rejects identical tasks, which protects the dashboard in 1.5.

Alternatives: compare titles in code, which misses other words and blocks valid cases; or embeddings, with another provider and a similarity threshold to tune. Only tasks that share a day are compared, and a task for a week shares its seven days; a correction to another day depends on the instructions.

### 14. Tasks for a week

Added after the first real test. The user wants "Tengo que comprar leche" to be saved and not to be asked for the day.

`Task` keeps one `date` and adds `whole_week`. If it is true, the date is always the Monday of that week and there is no time. `last_day` gives the end, so "does it share days with this range" is a single comparison for both kinds. Alternatives: a second optional field for the week, which allows tasks with both or none; or using Sunday as a deadline, which would make "for Sunday" and "for this week" the same.

- The week goes from Monday to Sunday. On a Sunday, "this week" is only that day; the reply says so and the user can correct it.
- The use case, not the model, chooses the current week when there is no day, so the result is always the same.
- A task of a week that has ended stays pending in that week, like one of a past day. Bringing it back belongs to the nightly review (1.8).

`Tasks.draft` builds and validates a task without saving it, so that `create_task` can compare it with the existing ones first.

## Risks / Trade-offs

- [The rules about asking and not acting on its own depend on the instructions, not on code] → evals for each one; nothing in this phase deletes data, and every change can be corrected.
- [The model can still choose a wrong date] → list of days, rejection of past dates, and the day of the week in the reply.
- [An answer to a question of the assistant is not understood, because there is no history] → it asks for the whole request again; solved in 1.2.
- [Each message costs more: tools add input tokens and at least one more request] → the tokens of each request are in the log; in the evals, a message uses on average 2.5 requests, 6200 input tokens and 290 output tokens, about 0.015 USD. With 30 messages per day that is about 14 USD per month, still without history, so prompt caching must be decided in 1.2.
- [Several requests can take long; each one has a timeout of 60 seconds] → acceptable locally; the total time is reviewed before the deployment in 1.7.
- [Evals can give different results in each run] → a failure is investigated, not hidden by repeating it until it passes.
- [Tasks are lost when the API restarts, also with `--reload`] → stated in `README.md` until 1.2.
