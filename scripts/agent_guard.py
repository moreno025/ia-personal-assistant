"""Block the actions of the coding agent that reach a secret or a database.

Claude Code runs it before each tool, with the request in JSON in the standard
input. It ends with 0 to let the action continue, or with 2 and a reason.
"""

import json
import re
import sys
from collections.abc import Mapping

SHELLS = {"Bash", "PowerShell", "Monitor"}
# The text that is searched or written is not checked, only which files it reaches.
FILE_FIELDS = {
    "Read": ["file_path"],
    "Edit": ["file_path"],
    "Write": ["file_path"],
    "NotebookEdit": ["notebook_path"],
    "Grep": ["path", "glob"],
    "Glob": ["path", "pattern"],
}

ENV_FILE = re.compile(
    r"(?<![\w)\]])\.env(?![\w-])(?!\.example(?!\.?[\w-]))", re.IGNORECASE
)
DATABASE_CLIENT = re.compile(
    r"(?<![\w-])(?:psql|pgcli|pg_dump|pg_dumpall|pg_restore|createdb|dropdb)"
    r"(?:\.exe)?(?![\w-])",
    re.IGNORECASE,
)
SUPABASE = re.compile(
    r"(?<![\w-])supabase(?:\.exe|\.cmd)?(?:@[^\s\"',]+)?(?=[\s\"',])([^;&|\n]*)",
    re.IGNORECASE,
)
WORD = re.compile(r"[^\s\"',()\[\]]+")
LINE_CONTINUATION = re.compile(r"[\\`]\r?\n")
QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'")
HOOKS_PATH = re.compile(r"core\.hookspath", re.IGNORECASE)
# With a value after the name, or after xargs, the same command changes it.
READ_HOOKS_PATH = re.compile(
    r"(?:^|[;&|(\n])[ \t]*git config (?:(?:--(?:get|local|global|show-origin)|get) )*"
    r"core\.hookspath[ \t]*(?=$|[;&|)\r\n])",
    re.IGNORECASE,
)
# Git accepts a long option cut short, such as --no-veri.
NO_VERIFY = re.compile(r"\bgit\b.*--no-ver(?:i(?:fy?)?)?(?![\w-])", re.DOTALL)
SHORT_NO_VERIFY = re.compile(
    r"\bgit\b[^;&|\n]*\scommit\b[^;&|\n]*\s-[aeiopqsvz]*n[a-zA-Z]*(?=\s|$)"
)

ENV_REASON = (
    "Blocked: real .env files are private. Use .env.example, or ask the user. "
    "If this is only text, such as a commit message, write it in another way."
)
DATABASE_REASON = (
    "Blocked: the user runs every command that reaches a database. "
    "Give them the command, say what it does and wait for the result."
)
GIT_REASON = "Blocked: the check of the commits cannot be skipped or moved."
FAILURE_REASON = "Blocked: the guard could not read the request."


def reason_to_block(tool: str, arguments: Mapping[str, object]) -> str | None:
    """Return why the action is blocked, or None if it can continue."""
    if tool in SHELLS:
        command = arguments["command"]
        if not isinstance(command, str):
            raise TypeError("the command is not a text")
        return _check_command(LINE_CONTINUATION.sub(" ", command))
    for field in FILE_FIELDS.get(tool, []):
        if ENV_FILE.search(str(arguments.get(field, ""))):
            return ENV_REASON
    return None


def _check_command(command: str) -> str | None:
    if ENV_FILE.search(command):
        return ENV_REASON
    if DATABASE_CLIENT.search(command) or any(
        _reaches_database(WORD.findall(match[1]))
        for match in SUPABASE.finditer(command)
    ):
        return DATABASE_REASON
    if (
        HOOKS_PATH.search(READ_HOOKS_PATH.sub("", command))
        or NO_VERIFY.search(command)
        or SHORT_NO_VERIFY.search(QUOTED.sub('""', command))
    ):
        return GIT_REASON
    return None


def _reaches_database(words: list[str]) -> bool:
    """Decide from the words that follow the name of the Supabase command."""
    names = [word.lower() for word in words if not word.startswith("-")]
    options = {word.split("=")[0].lower() for word in words if word.startswith("-")}
    if "migration" in names or "migrations" in names:
        return not {"new", "list"} & set(names)
    if "stop" in names:
        return "--no-backup" in options
    if "db" in names:
        hosted = options & {"--remote", "--linked", "--db-url"}
        return "test" not in names or bool(hosted)
    return False


def main() -> int:
    """Read the request and return the exit code that Claude Code expects."""
    try:
        request = json.loads(sys.stdin.buffer.read())
        reason = reason_to_block(request["tool_name"], request["tool_input"])
    except Exception:
        reason = FAILURE_REASON
    if reason is None:
        return 0
    print(reason, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
