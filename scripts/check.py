"""Run every quality check of the project with a single command.

Usage, from the root of the repository:
    uv run --project api python scripts/check.py [--database]

With --database, it also tests the local Supabase database, which must be running.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from migrations import find_destructive

ROOT = Path(__file__).resolve().parent.parent
API = ROOT / "api"
WEB = ROOT / "web"
SCRIPTS = str(ROOT / "scripts")
SUPABASE = "supabase@3.7.0"
HOOKS = ".githooks"

CHECKS: dict[str, list[str]] = {
    "format": ["ruff", "format", "--check", "--config", "pyproject.toml", ".", SCRIPTS],
    "lint": ["ruff", "check", "--config", "pyproject.toml", ".", SCRIPTS],
    "types": ["mypy", ".", SCRIPTS],
    "tests": ["pytest", "-q"],
}
WEB_CHECKS = ["lint", "types", "test"]
# Invented: Next.js validates its configuration even to generate types.
WEB_CONFIG = {
    "API_URL": "http://127.0.0.1:8000",
    "SUPABASE_URL": "http://127.0.0.1:55321",
    "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_example",
}


def main() -> int:
    """Run all the checks, even if one fails, and return the exit code."""
    parser = argparse.ArgumentParser(description="Run every quality check.")
    parser.add_argument(
        "--database", action="store_true", help="also test the local database"
    )
    database = parser.parse_args().database

    failed: list[str] = []
    for name, command in CHECKS.items():
        print(f"\n== {name} ==", flush=True)
        result = subprocess.run([sys.executable, "-m", *command], cwd=API)
        if result.returncode != 0:
            failed.append(name)
    failed += check_repository()
    failed += check_web()
    if database:
        failed += check_database()

    if failed:
        print(f"\nFailed checks: {', '.join(failed)}")
        return 1
    print("\nAll checks passed")
    return 0


def check_repository() -> list[str]:
    """Check what protects the secrets and the data, and return what failed."""
    print("\n== repository ==", flush=True)
    failed = []
    if files := stored_env_files():
        print(f"Real environment files stored in Git: {', '.join(files)}")
        failed.append("environment files")
    # Nobody commits in GitHub, so it does not need the hook.
    if "CI" not in os.environ and git("config", "core.hooksPath") != HOOKS:
        print(f"Turn on the check of the commits: git config core.hooksPath {HOOKS}")
        failed.append("commit hook")
    if problems := destructive_migrations(ROOT / "supabase" / "migrations"):
        print("\n".join(problems))
        print("If it is intended, write above it: -- destructive: REASON")
        failed.append("migrations")
    return failed


def git(*arguments: str) -> str:
    """Return what a Git command writes, without the last line break."""
    result = subprocess.run(
        ["git", *arguments], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"
    )
    return result.stdout.strip()


def stored_env_files() -> list[str]:
    """Return the environment files in Git that are not examples."""
    return [
        path
        for path in git("ls-files").splitlines()
        if (name := path.rsplit("/", 1)[-1]) == ".env"
        or (name.startswith(".env.") and name != ".env.example")
    ]


def destructive_migrations(folder: Path) -> list[str]:
    """Describe each destructive statement that does not say why."""
    return [
        f"{path.name}:{finding.line}: {finding.problem}"
        for path in sorted(folder.glob("*.sql"))
        for finding in find_destructive(path.read_text(encoding="utf-8"))
    ]


def check_web() -> list[str]:
    """Run the checks of the web app and return what failed."""
    npm = shutil.which("npm")
    if npm is None:
        print("\n== web ==\nnpm was not found: install Node.js 24")
        return ["web"]
    if not (WEB / "node_modules").is_dir():
        print("\n== web ==\nInstall the packages first: npm ci --prefix web")
        return ["web"]
    failed = []
    for name in WEB_CHECKS:
        print(f"\n== web {name} ==", flush=True)
        result = subprocess.run(
            [npm, "run", name],
            cwd=WEB,
            env=os.environ | WEB_CONFIG,
            stdin=subprocess.DEVNULL,
        )
        if result.returncode != 0:
            failed.append(f"web {name}")
    return failed


def check_database() -> list[str]:
    """Test the access rules and the adapters, and return what failed."""
    print("\n== database ==", flush=True)
    npx = shutil.which("npx")
    if npx is None:
        print("npx was not found: install Node.js 20 or later")
        return ["database"]
    supabase = [npx, "--yes", SUPABASE]
    # Never the configuration of the API: it can point to the hosted database.
    status = subprocess.run(
        [*supabase, "status", "-o", "json"],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    try:
        values = json.loads(status.stdout)
        local = {
            "TEST_SUPABASE_URL": values["API_URL"],
            "TEST_SUPABASE_SECRET_KEY": values["SECRET_KEY"],
            "TEST_SUPABASE_PUBLISHABLE_KEY": values["PUBLISHABLE_KEY"],
        }
    except (ValueError, KeyError, TypeError):
        print(f"The local database is not running. Start it with: npx {SUPABASE} start")
        return ["database"]

    rules = subprocess.run(
        [*supabase, "test", "db"], cwd=ROOT, stdin=subprocess.DEVNULL
    )
    adapters = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-m", "database"],
        cwd=API,
        env=os.environ | local,
    )
    failed = []
    if rules.returncode != 0:
        failed.append("database rules")
    if adapters.returncode != 0:
        failed.append("database adapters")
    return failed


if __name__ == "__main__":
    sys.exit(main())
