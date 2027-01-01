# Proposal

## Why

The repository is public. The commits are checked for keys, but personal data, such as an email address, has no format that a tool can recognize. Besides, the guard of the coding agent blocks a command that only reads where Git looks for the hooks.

## What Changes

- A commit is rejected if its files, their names or its message contain a word of a private list, which never leaves the computer.
- The coding agent can read where Git looks for the hooks, but still cannot change it.

Out of scope:

- Checking this in GitHub, which would need the list outside the computer. The text of a pull request is not checked either.
- Detecting personal data that is not in the list.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-safeguards`: private words in the commits, and reading the configuration of the hooks.

## Impact

- New: `.githooks/commit-msg`, `.githooks/private-words.sh` and the tests of the hooks.
- Changed: `.githooks/pre-commit`, `scripts/agent_guard.py`, `.gitignore` and the documentation.
- Each copy of the repository needs its own `.private-words`. Without it, no commit is possible.
