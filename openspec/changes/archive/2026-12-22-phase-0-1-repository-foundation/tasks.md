# Tasks

## 1. Memory and instructions

- [x] 1.1 Translate the plan into `docs/requirements.md`; verify that it keeps every requirement, phase and table row of the original
- [x] 1.2 Create `docs/decisions.md` and `docs/structure.md`; verify that the structure describes every important folder and file
- [x] 1.3 Create `PROGRESS.md`, `CLAUDE.md` and `README.md`; verify that the files they point to exist
- [x] 1.4 Add the short context to `openspec/config.yaml`; verify that `openspec context --json` reports no errors

## 2. Ignored files

- [x] 2.1 Create `.gitignore`; verify with `git check-ignore` that it ignores `.env`, `.venv/`, `node_modules/` and caches, but not `.env.example`

## 3. Python skeleton and checks

- [x] 3.1 Create `api/pyproject.toml` and `api/uv.lock` with the development tools; verify that `uv sync --project api` succeeds
- [x] 3.2 Write `api/tests/test_architecture.py`; verify that it detects forbidden imports in sample code
- [x] 3.3 Create the `domain`, `application`, `adapters/inbound` and `adapters/outbound` packages with a description of each layer; verify that the architecture test passes
- [x] 3.4 Create `scripts/check.py` and document it in `README.md`; verify that it returns 0 when everything passes and another code when a tool fails
- [x] 3.5 Create `.github/workflows/check.yml` with the same command; verify that the YAML is valid and record the pending remote run

## 4. Claude Code configuration

- [x] 4.1 Create `.claude/settings.json`; verify that the JSON is valid and that reading a dummy `.env` is denied

## 5. Final check

- [x] 5.1 Run the single command and `openspec validate --all --strict`; verify that both finish without errors
- [x] 5.2 Review the repository structure; verify that it is approved

## Workflow follow-up

- Update the memory files, archive this change and make the first commit.
