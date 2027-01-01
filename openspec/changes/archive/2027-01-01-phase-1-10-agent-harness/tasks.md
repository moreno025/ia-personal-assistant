# Tasks

The user runs every step marked with (user): installing programs, GitHub settings and anything that touches a database. Nothing is pushed without asking. Tests use invented secrets, built in pieces so that no file contains a complete one.

## 1. Secrets in the commits

- [x] 1.1 (user) Install gitleaks 8.30.1; verify with `gitleaks version`
- [x] 1.2 Create `.gitleaks.toml` with the two rules of design 4; verify in a temporary repository that it finds a key of Anthropic, one of Supabase and one of VAPID, and ignores the `.env.example` files
- [x] 1.3 Scan the whole history with the values hidden; verify that there are no findings, or that each one is an invented value allowed on its own. With a real secret, stop and tell the user
- [x] 1.4 Create `.githooks/pre-commit` and `.gitattributes`; verify in a temporary repository that it rejects a secret, a forced `.env` and a missing gitleaks, accepts a normal commit, and is stored as executable with Unix line endings
- [x] 1.5 Explain in `README.md` how to install gitleaks and turn on the hook, and turn it on in this copy; verify that `git config core.hooksPath` shows `.githooks` and that the commands of the README work as written

## 2. Secrets in GitHub

- [x] 2.1 Add the `secrets` job with the whole history and the verified download; verify the SHA-256 against the published file, and that the same command passes locally
- [x] 2.2 Make `check.py` fail with a real `.env` in Git, or without the hook outside GitHub; verify both failures and that they disappear when corrected

## 3. Guard of the agent

- [x] 3.1 Prepare `scripts/tests/` and include it in `check.py`; verify that a test that fails makes the command fail, and that types and lint also cover it
- [x] 3.2 Write the function that decides and its tests, with each row of the table of design 3, chained commands, both shells and Windows paths; verify that they pass
- [x] 3.3 Write the input and output of `scripts/agent_guard.py`; verify with tests that an invalid request ends with 2 and that the reason never includes the content of a file
- [x] 3.4 Add the hook and the permissions to `.claude/settings.json`, after the user confirms it; verify in a new session that `db reset --help`, `git commit --no-verify --dry-run` and reading a nonexistent `.env.production` are blocked, also in auto mode, and that the connectors of Supabase and Neon are not available
- [x] 3.5 Check that it fails closed by pointing the hook to a program that does not exist, and restore it; verify that the command was blocked
- [x] 3.6 Measure the time that the guard adds to a command; verify that it is under half a second, or tell the user before continuing

## 4. Destructive migrations

- [x] 4.1 Write the function that finds destructive statements and its tests, with every scenario of the spec; verify that they pass and that the five current migrations have no findings
- [x] 4.2 Add it to `check.py`; verify with a temporary migration that `drop table` fails with its file and line, and passes with a reason
- [x] 4.3 Add the comment with the reason to the `supabase-migration` skill; verify that its example passes the check

## 5. Instructions and documentation

- [x] 5.1 Move the common instructions to `AGENTS.md` and import it in `CLAUDE.md`; verify in a new session that `/memory` shows both files and that no rule was lost
- [x] 5.2 Update `docs/requirements.md`: the row of 1.10, the coding agent harness and the limit of 30 evals; verify that it matches `docs/decisions.md`
- [x] 5.3 Record the decisions in `docs/decisions.md` and the new files in `docs/structure.md`; verify that every path exists

## 6. Final check

- [x] 6.1 Run `uv run --project api python scripts/check.py` and `openspec validate --all --strict`; verify that both pass
- [x] 6.2 Push the branch with the permission of the user and open the pull request; verify that `check`, `database` and `secrets` pass
- [x] 6.3 (user) Make `secrets` a required check of `main` and turn on the alerts and security updates of Dependabot; verify both with `gh api`
