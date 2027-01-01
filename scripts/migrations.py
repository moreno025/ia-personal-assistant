"""Find the statements of a migration that delete data or turn off its protection."""

import re
from dataclasses import dataclass

REASON = re.compile(r"\s*--\s*destructive:\s*\S", re.IGNORECASE)
# Names between double quotes are matched to skip them, because they can contain "--".
IGNORED = re.compile(r"\"[^\"]*\"|--[^\n]*|/\*.*?\*/|'(?:[^']|'')*'", re.DOTALL)

ALWAYS = {
    "deletes a table or a schema": re.compile(r"\bdrop\s+(?:table|schema)\b"),
    "empties a table": re.compile(r"\btruncate\s+(?!on\b|or\b)\w"),
    "turns off the access rules": re.compile(r"\bdisable\s+row\s+level\s+security\b"),
}
ALTER_TABLE = re.compile(r"\balter\s+table\b")
# COLUMN is optional in PostgreSQL: "drop old_date" also deletes a column.
DROP_COLUMN = re.compile(
    r"\bdrop\s+(?!constraint\b|not\s+null\b|default\b|identity\b|expression\b)"
)
WITHOUT_CONDITION = {
    "deletes every row": re.compile(r"\bdelete\s+from\b"),
    "changes every row": re.compile(
        r"\bupdate\s+(?:only\s+)?[\w.\"]+(?:\s+(?:as\s+)?\w+)?\s+set\b"
    ),
}


@dataclass(frozen=True)
class Finding:
    """A destructive statement without a written reason."""

    line: int
    problem: str


def find_destructive(sql: str) -> list[Finding]:
    """Return the destructive statements without a reason in the line above."""
    lines = sql.splitlines()
    code = IGNORED.sub(_hide, sql).lower()
    findings = []
    start = 0
    for statement in code.split(";"):
        first = start + len(statement) - len(statement.lstrip())
        line_above = sql.count("\n", 0, first) - 1
        if line_above < 0 or not REASON.match(lines[line_above]):
            findings += [
                Finding(sql.count("\n", 0, start + position) + 1, problem)
                for position, problem in _problems(statement)
            ]
        start += len(statement) + 1
    return findings


def _hide(match: re.Match[str]) -> str:
    """Replace a comment or a text with spaces, keeping the position of the rest."""
    text = match[0]
    return text if text.startswith('"') else re.sub(r"[^\n]", " ", text)


def _problems(statement: str) -> list[tuple[int, str]]:
    found = [
        (match.start(), problem)
        for problem, pattern in ALWAYS.items()
        for match in pattern.finditer(statement)
    ]
    if ALTER_TABLE.search(statement):
        found += [
            (match.start(), "deletes a column")
            for match in DROP_COLUMN.finditer(statement)
        ]
    found += [
        (match.start(), problem)
        for problem, pattern in WITHOUT_CONDITION.items()
        for match in pattern.finditer(statement)
        if not _has_condition(statement[match.end() :])
    ]
    return sorted(found)


def _has_condition(rest: str) -> bool:
    """Look for the WHERE of this statement, not the one of a query inside it."""
    depth = 0
    for match in re.finditer(r"[()]|\bwhere\b", rest):
        if match[0] == "(":
            depth += 1
        elif match[0] == ")":
            depth -= 1
            if depth < 0:
                return False
        elif depth == 0:
            return True
    return False
