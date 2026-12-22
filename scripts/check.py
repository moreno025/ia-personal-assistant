"""Run every quality check of the project with a single command.

Usage, from the root of the repository:
    uv run --project api python scripts/check.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = ROOT / "api"
SCRIPTS = str(ROOT / "scripts")

# Each check runs inside api/, where pyproject.toml configures the tools.
CHECKS: dict[str, list[str]] = {
    "format": ["ruff", "format", "--check", "--config", "pyproject.toml", ".", SCRIPTS],
    "lint": ["ruff", "check", "--config", "pyproject.toml", ".", SCRIPTS],
    "types": ["mypy", ".", SCRIPTS],
    "tests": ["pytest", "-q"],
}


def main() -> int:
    """Run all the checks, even if one fails, and return the exit code."""
    failed: list[str] = []
    for name, command in CHECKS.items():
        print(f"\n== {name} ==", flush=True)
        # sys.executable is the Python of the uv environment.
        result = subprocess.run([sys.executable, "-m", *command], cwd=API)
        if result.returncode != 0:
            failed.append(name)

    if failed:
        print(f"\nFailed checks: {', '.join(failed)}")
        return 1
    print("\nAll checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
