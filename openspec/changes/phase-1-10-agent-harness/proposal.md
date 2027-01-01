# Proposal

## Why

The rules that protect the secrets and the data are mostly written instructions, and an instruction can be ignored by mistake. The repository is public and stage 2 adds more tables, so phase 1.10 turns the important rules into checks that run on their own.

## What Changes

- A commit that contains a secret, or a real `.env` file, is rejected on the computer. GitHub repeats the check over the whole history.
- The coding agent cannot reach a database: not with the connectors of Supabase and Neon, nor with the commands that change or query one. The user keeps running those commands.
- The coding agent cannot name a real `.env` file in a command or open it with its tools. Today only the direct reading of some names is denied.
- The coding agent cannot skip the check of the commits, and has to ask before changing these protections.
- A migration that deletes data or turns off the access rules fails the checks, unless it says why in the file.
- The common instructions move to `AGENTS.md`, which other agents also read. `CLAUDE.md` imports it.
- GitHub proposes the security updates of the dependencies.
- `docs/requirements.md` adds this phase, and its limit of evals matches the one already decided, 30.

Out of scope:

- Protecting against an agent or a person that tries to avoid the checks on purpose.
- Isolating the agent in a container or a virtual machine.
- Routine updates of dependencies that do not fix a vulnerability.
- Running the evals in GitHub, which costs money.
- Subagents, new skills and changes in the app, the API or the database.

## Capabilities

### New Capabilities

- `repository-safeguards`: what the repository rejects on its own to protect the secrets, the data and its own checks.

### Modified Capabilities

None.

## Impact

- New: `AGENTS.md`, `.gitattributes`, `.gitleaks.toml`, `.githooks/pre-commit`, and the guard, the check of the migrations and their tests in `scripts/`.
- Changed: `CLAUDE.md`, `.claude/settings.json`, the `supabase-migration` skill, `scripts/check.py`, the test settings in `api/pyproject.toml` and `.github/workflows/check.yml`.
- New tool on each computer: gitleaks, free and open source. Without it, no commit is possible in a configured copy.
- GitHub: a new required check and the security updates of Dependabot. The user turns on both.
- Documentation: `README.md`, `docs/requirements.md`, `docs/decisions.md` and `docs/structure.md`.
