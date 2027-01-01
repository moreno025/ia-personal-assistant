import io
import json
import sys

import pytest

import agent_guard
from agent_guard import DATABASE_REASON, ENV_REASON, GIT_REASON, reason_to_block


@pytest.mark.parametrize("shell", ["Bash", "PowerShell", "Monitor"])
@pytest.mark.parametrize(
    "command",
    [
        "cat api/.env",
        "python -c \"print(open('api/.env').read())\"",
        r"Get-Content C:\project\api\.env",
        "cp web/.env.example web/.env.local",
        "docker run --env-file=.env.production app",
        "cat api/.env*",
        "cat api/.ENV",
        "cat .env.example.local",
    ],
)
def test_environment_files_are_blocked_in_every_shell(shell: str, command: str) -> None:
    assert reason_to_block(shell, {"command": command}) == ENV_REASON


@pytest.mark.parametrize(
    "command",
    [
        "cat api/.env.example",
        "echo See api/.env.example.",
        'node -e "console.log(process.env.API_URL)"',
        "grep -rn import.meta.env web",
        'python -c "import os; os.environ"',
        "source .venv/bin/activate",
    ],
)
def test_similar_names_are_not_environment_files(command: str) -> None:
    assert reason_to_block("Bash", {"command": command}) is None


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("Read", {"file_path": r"C:\project\web\.env.production"}),
        ("Edit", {"file_path": "/project/api/.env"}),
        ("Write", {"file_path": "/project/.env.local", "content": ""}),
        ("NotebookEdit", {"notebook_path": "/project/.env"}),
        ("Grep", {"pattern": "KEY", "path": "api/.env"}),
        ("Grep", {"pattern": "KEY", "glob": "**/.env*"}),
        ("Glob", {"pattern": "**/.env.local"}),
    ],
)
def test_file_tools_do_not_reach_environment_files(
    tool: str, arguments: dict[str, object]
) -> None:
    assert reason_to_block(tool, arguments) == ENV_REASON


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("Read", {"file_path": "/project/api/.env.example"}),
        ("Write", {"file_path": "/project/README.md", "content": "Create api/.env"}),
        ("Grep", {"pattern": r"\.env", "path": "docs"}),
    ],
)
def test_file_tools_can_mention_environment_files(
    tool: str, arguments: dict[str, object]
) -> None:
    assert reason_to_block(tool, arguments) is None


@pytest.mark.parametrize(
    "command",
    [
        "npx supabase@3.7.0 db reset",
        "git status && npx --yes supabase@3.7.0 db reset",
        "supabase --workdir . db push --remote",
        "supabase \\\n  db reset",
        "supabase `\r\n  db reset",
        "supabase db query 'select 1'",
        "npx supabase@3.7.0 migration up",
        "npx supabase@3.7.0 migration repair --status applied 1",
        "supabase stop --no-backup",
        "supabase test db --linked",
        "python -c \"run(['supabase', 'db', 'reset'])\"",
        "psql postgresql://localhost",
        "docker exec -it database psql -U postgres",
        "/usr/bin/pg_dump app",
        "psql.exe -l",
    ],
)
def test_database_commands_are_blocked(command: str) -> None:
    assert reason_to_block("Bash", {"command": command}) == DATABASE_REASON


@pytest.mark.parametrize(
    "command",
    [
        "npx supabase@3.7.0 migration new create_goals < /dev/null",
        "npx supabase@3.7.0 migration list --remote",
        "npx supabase@3.7.0 start",
        "npx supabase@3.7.0 status -o json",
        "npx supabase@3.7.0 stop",
        "npx supabase@3.7.0 test db",
        "cat supabase/migrations/1_create.sql",
        "uv run --project api python scripts/check.py",
    ],
)
def test_other_supabase_commands_continue(command: str) -> None:
    assert reason_to_block("Bash", {"command": command}) is None


@pytest.mark.parametrize(
    "command",
    [
        "git commit --no-verify -m text",
        'git commit -m "one; two" --no-verify',
        "git commit --no-veri -m text",
        "git commit -n -m text",
        "git commit -anm text",
        "git -C . commit -m 'text' -n",
        "git push --no-verify",
        "git config core.hooksPath /dev/null",
        "git -c core.hookspath= commit -m text",
        "git config --unset core.hooksPath",
        "git config core.hooksPath \\\n  /dev/null",
        "git config core.hooksPath; git config core.hooksPath /dev/null",
        "echo /dev/null | xargs git config core.hooksPath",
    ],
)
def test_the_check_of_the_commits_cannot_be_skipped(command: str) -> None:
    assert reason_to_block("Bash", {"command": command}) == GIT_REASON


@pytest.mark.parametrize(
    "command",
    [
        "git commit -m 'docs: explain the option -n of head'",
        "git commit -am text",
        "git commit --amend --no-edit",
        "git log --oneline -n 5",
        "git commit -m text && head -n 5 README.md",
        "git config core.hooksPath",
        "git status; git config --get core.hooksPath && git log",
    ],
)
def test_other_git_commands_continue(command: str) -> None:
    assert reason_to_block("Bash", {"command": command}) is None


def run_main(monkeypatch: pytest.MonkeyPatch, request: bytes) -> int:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(request)))
    return agent_guard.main()


def test_main_lets_a_normal_command_continue(monkeypatch: pytest.MonkeyPatch) -> None:
    request = {"tool_name": "Bash", "tool_input": {"command": "echo canción"}}
    assert run_main(monkeypatch, json.dumps(request, ensure_ascii=False).encode()) == 0


def test_main_blocks_without_repeating_the_request(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    command = "echo private-text > api/.env"
    request = {"tool_name": "Bash", "tool_input": {"command": command}}
    assert run_main(monkeypatch, json.dumps(request).encode()) == 2
    output = capsys.readouterr()
    assert output.err.strip() == ENV_REASON
    assert "private-text" not in output.out + output.err


@pytest.mark.parametrize(
    "request_text",
    [
        b"",
        b"not json",
        b"[]",
        b"{}",
        b'{"tool_name": "Bash", "tool_input": {}}',
        b'{"tool_name": "Bash", "tool_input": {"command": 1}}',
        b'{"tool_name": "Read", "tool_input": null}',
    ],
)
def test_main_blocks_what_it_does_not_understand(
    monkeypatch: pytest.MonkeyPatch, request_text: bytes
) -> None:
    assert run_main(monkeypatch, request_text) == 2
