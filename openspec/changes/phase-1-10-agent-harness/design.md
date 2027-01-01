# Design

## Context

- `.claude/settings.json` denies reading `.env`, `.env.local` and `.env.*.local`, and asks before `git push`, `vercel` and the `db push` and `db reset` commands of Supabase. It says nothing about connectors or `psql`.
- There are no Git hooks. GitHub has secret scanning with push protection for the formats it knows, and `main` only accepts pull requests that pass `check` and `database`.
- `scripts/check.py` is the single command of checks. Its tools run from `api/`, and there are no tests for `scripts/`.
- The user already runs every command that touches a database (`supabase-migration` skill).
- Development is on Windows with Git Bash, and GitHub runs Linux.

Checked in the documentation of Claude Code on January 1, 2027:

- A `Read` or `Edit` rule covers the file tools and the shell commands that Claude Code recognizes, such as `cat`, but not a script that opens the file.
- A hook that cannot start, times out or ends with a code other than 0 or 2 lets the action continue, unless it has `"onFailure": "block"`.
- `AGENTS.md` is not read by default when there is a `CLAUDE.md`, which can import it with `@AGENTS.md`.

## Goals / Non-Goals

**Goals:**

- Each barrier has tests and can be seen failing.
- When in doubt, block: a false alarm costs a message, and a leak means changing a key.

**Non-Goals:**

- Understanding a shell command completely. The guard looks for patterns in its text.

## Decisions

### 1. Several layers, because each one has a gap

| Layer | Acts on | Gap |
| --- | --- | --- |
| Permissions of Claude Code | Agent | Does not see inside scripts |
| Guard before each tool | Agent | Only looks at the text of the command |
| `pre-commit` hook of Git | Agent and user | `--no-verify`, or a copy that is not configured |
| GitHub | Everyone | Arrives after the push: the key must be changed anyway |

### 2. No access to the database instead of detecting dangerous SQL

The guard blocks the tools that reach a database, whatever the SQL says. Reading the SQL of a command would let through a file, a variable or a function, and the hosted database also has personal data that should not be read.

`permissions.deny` removes the complete connectors, which also covers the tools they add later:

- `mcp__claude_ai_Supabase__*` and `mcp__plugin_supabase_supabase__*`
- `mcp__plugin_neon_neon__*`, which this project does not use

`db push` and `db reset` move from `ask` to `deny`. The agent loses the search of documentation and the advisors of the Supabase connector: the first is on its website and the second is in the dashboard.

Alternative: denying only the tools that write. The list would have to be reviewed with each new tool, and reading data would stay possible.

### 3. The guard

`scripts/agent_guard.py` uses only the standard library. It reads the request in JSON from the standard input, and ends with 0 to let it continue or with 2 and a reason to block it. A pure function decides, so that the tests do not need processes.

```json
{
  "matcher": "Bash|PowerShell|Monitor|Read|Edit|Write|NotebookEdit|Grep|Glob",
  "hooks": [{
    "type": "command",
    "command": "uv",
    "args": ["run", "--no-project", "python", "${CLAUDE_PROJECT_DIR}/scripts/agent_guard.py"],
    "timeout": 10,
    "onFailure": "block"
  }]
}
```

With `args` there is no shell, so it works the same in Windows and Linux. `uv` is already required, and `--no-project` avoids installing packages in each call.

| Rule | Blocks | Lets through |
| --- | --- | --- |
| Database | `psql`, `pg_dump`, `pg_restore`, `dropdb`; `supabase db ...`; `supabase migration` except `new` and `list`; `supabase stop --no-backup` | `supabase start`, `status`, `test db`, `migration new` |
| Environment files | A path, file pattern or command with `.env` or `.env.*` as the name of a file | `.env.example`, `process.env.X` |
| Git | `commit` with `--no-verify` or `-n`, and any use of `core.hooksPath` | Other commits |

In the file tools only the path and the pattern of file names are checked, not the text that is searched or written, so the documentation can still mention `.env`. `Monitor` also runs commands, so it is checked like a shell. In a shell the whole text is checked. A commit message that names `.env` is therefore blocked: it is written in another way.

`Edit` of `.claude/settings.json`, `scripts/agent_guard.py`, `.githooks/**` and `.gitleaks.toml` goes to `ask`.

Alternative: a script in Node, which starts faster. Python is chosen because the checks, types and tests of `scripts/` already use it. The time that it adds is measured in the tasks.

### 4. gitleaks for the secrets

The hook is `.githooks/pre-commit`, a short `sh` script that Git also runs in Windows. It rejects real `.env` files in the index, fails if gitleaks is missing and runs it on the staged changes with the values hidden. It is turned on once per copy with `git config core.hooksPath .githooks`.

`.gitleaks.toml` extends the default rules and adds `sb_secret_` keys and `VAPID_PRIVATE_KEY`, whose 43 characters have no recognizable format. Invented values are allowed one by one, never a complete folder.

`.gitattributes` keeps the script with Unix line endings, and it is stored as executable. Otherwise it would fail in Linux.

In GitHub, a new `secrets` job downloads the whole history and a fixed version of gitleaks, verified with its SHA-256, and runs the same configuration.

Alternatives: the `pre-commit` framework adds another tool and its own environments to manage a single hook. Our own regular expressions would be worse than rules maintained by others. The official action of gitleaks is one more dependency for something that takes three lines.

### 5. Migrations

`scripts/migrations.py` has the function that finds destructive statements, and `check.py` runs it over `supabase/migrations/`. It ignores comments and texts between quotes, but it does look inside the body of functions. The reason is written above the statement:

```sql
-- destructive: the column was replaced by planned_on in the previous migration
alter table public.tasks drop column old_date;
```

The reason stays in the file and is seen in the pull request. The five current migrations need no comment, because `drop constraint` does not delete data. Changing the type of a column can also lose data, but it is usually harmless, so it is left to the review.

Alternative: a parser of PostgreSQL. It is more exact, but it is a compiled dependency for a check that only has to draw attention.

### 6. What `check.py` adds

- Tests of `scripts/`, in `scripts/tests/`, with the same pytest of the API.
- Migrations, and real `.env` files stored in Git.
- That `core.hooksPath` is `.githooks`. It is skipped when `CI` is defined, because nobody commits there.

### 7. `AGENTS.md`

It receives the current content of `CLAUDE.md`, which is left with `@AGENTS.md` and only what is specific to Claude Code. A symbolic link needs special permissions in Windows.

## Risks / Trade-offs

- [The guard can be avoided: `grep -r` over a folder, a name built in pieces, or a script that was written before] → It protects from mistakes, not from bad intentions. Git and GitHub are behind it.
- [The API and the tests that the agent starts do read `.env`] → Needed to work. The values are never printed, as `api-configuration` requires.
- [An error in the guard blocks every command of the agent] → It is intended. The user fixes the file, or removes the hook from `.claude/settings.json`, in an editor.
- [`onFailure` needs Claude Code 2.1.295 or later; before it, a failure lets the action continue] → The README says the version. The current one is 2.1.358.
- [False alarms of gitleaks] → Each one is allowed with its exact value.
- [A secret appears in the history when it is scanned for the first time] → Stop, tell the user and change the key first. Rewriting the history is a separate decision.

## Migration Plan

1. Scan the history before anything else.
2. Install gitleaks and turn on the hook in the current copy.
3. Merge with the new `secrets` job passing, and only then make it required: a required check that does not exist yet would block every pull request.

To go back, revert the commit, run `git config --unset core.hooksPath` and remove the required check.
