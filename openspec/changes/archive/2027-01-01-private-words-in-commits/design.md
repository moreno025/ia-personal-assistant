# Design

## Context

The `pre-commit` hook runs before the message of the commit exists, so the message needs another hook, `commit-msg`.

## Goals / Non-Goals

**Goals:** reject what the user considers private, without storing in the repository what that is.

**Non-Goals:** recognizing personal data on its own.

## Decisions

- **The list is `.private-words`, ignored by Git.** In `.gitleaks.toml` it would publish what it protects.
- **A missing or empty list rejects the commit**, like a missing gitleaks. A check must not be missing in silence.
- **All the stored files are checked, not only the changes.** It is simpler, and it also finds what was there before a word was added.
- **Plain text, without regular expressions, and also inside longer words.** A false alarm is better than a leak, and an email address has dots that would need care.
- **The message gives the file and the line, not the text.**
- **The guard removes the exact form that only reads the path of the hooks and blocks any other use.** With a value after the name, or after `xargs`, the same command changes it.

## Risks / Trade-offs

- [A new copy or worktree does not have the list] → The commit is rejected and the README says how to create it.
- [A word written in another way, or inside an image, is not found] → The diff is still reviewed.
