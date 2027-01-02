---
name: new-tool
description: Add a tool that the assistant can use, or change an existing one. Covers its schema, validation, confirmation, tests and eval.
---

# New tool

A tool only translates between the model and a use case. Example to follow: `CompleteTask` in `api/application/task_tools.py`. What they share is in `tool_base.py`, and `tools.py` has the list of all of them and the session that runs them.

## 1. Before writing code

- Check that the tool is in the table of `docs/requirements.md` and in the specs of the active OpenSpec change. If it is not, propose it first.
- Decide whether it needs confirmation. It does if it cannot be undone or if it is an idea of the assistant. The code enforces it, as in `DeleteTask`: only the next message of the user can confirm.

## 2. Use case

- Write the rules in `domain/` or in a use case of `application/`, never in the tool: the dashboard must be able to reuse them.
- Reject with an error whose message explains the reason. The model reads it to correct itself or to ask the user.

## 3. Tool

Create a subclass of `Tool`, in the module of its subject (`task_tools.py`, `plan_tools.py`, `settings_tools.py`, `review_tools.py`, `memory_tools.py` or a new one), and add it to `TOOLS` in `tools.py`. Add its new errors to those that `ToolSession.run` returns to the model:

- `name`, and `changes_data = True` if it changes anything. The chat uses it to warn after a failure.
- The docstring is what the model reads: what it does, when to use it and when not to.
- Each field is an argument with a `description`. Every field is required. If the user may not say the value, accept `None` and say so; otherwise the model can invent it.
- Do not use defaults, `min_length`, `ge` or similar in the fields: strict schemas reject or ignore them. Limits go in the use case and are mentioned in the description.
- `run` calls the use case and returns only what the model needs, without calculations left for the model to do.
- If a decision depends on existing data, the code must show that data before acting. An instruction to look first can be ignored.

What a tool needs, such as a use case, goes in `ToolContext`, and `AssistantTools` receives it.

## 4. Instructions

Change `INSTRUCTIONS` in `api/application/chat.py` only for behavior that affects several tools or the replies. Remove what is no longer true.

## 5. Tests, without cost

- Rules of the use case, on both sides of each limit.
- In the test of its module, such as `api/tests/test_task_tools.py`: the result, each error, and that an error changes nothing. The tests of schemas and descriptions of that file already include every tool of `TOOLS`; update the list of names and the number of tools expected by the fake model of `api/tests/test_chat.py`.
- The log contains the name of the tool and nothing private.

Run `uv run --project api python scripts/check.py`.

## 6. Eval, with cost

- Add to `api/evals/cases.py` a phrase that must use the tool and, if it changes data, another one that must not. Keep between 10 and 40 cases with invented data: replace the least useful ones.
- Ask the user before running them. Try the new case several times first, then all of them:

```bash
uv run --directory api python -m evals.run --repeat 5 --only NAME
uv run --directory api python -m evals.run
```

- If a case fails, find out why. Change the phrase only if it is ambiguous, not to make it pass.
