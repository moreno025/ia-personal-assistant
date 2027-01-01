"""Protect the hexagonal architecture: dependencies must point inwards."""

import ast
import sys
from pathlib import Path

import pytest

API_ROOT = Path(__file__).resolve().parent.parent


def imported_packages(source: str) -> set[str]:
    """Return the top-level packages imported by some Python source code."""
    packages: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            packages.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            packages.add(node.module.split(".")[0])
    return packages


def forbidden_imports(layer: str, source: str) -> set[str]:
    """Return the imports that break the rules of a layer."""
    packages = imported_packages(source)
    if layer == "domain":
        return packages - sys.stdlib_module_names - {"domain"}
    if layer == "application":
        return packages & {
            "adapters",
            "config",
            "cron",
            "main",
            "anthropic",
            "fastapi",
            "httpx",
            "jwt",
            "postgrest",
            "py_vapid",
            "pywebpush",
            "vercel",
        }
    raise ValueError(f"Unknown layer: {layer}")


@pytest.mark.parametrize("layer", ["domain", "application"])
def test_layer_respects_its_boundaries(layer: str) -> None:
    files = list((API_ROOT / layer).rglob("*.py"))
    assert files, f"No Python files found in {layer}/"

    violations = {
        str(file.relative_to(API_ROOT)): forbidden
        for file in files
        if (forbidden := forbidden_imports(layer, file.read_text(encoding="utf-8")))
    }

    assert violations == {}


@pytest.mark.parametrize(
    ("layer", "source", "expected"),
    [
        ("domain", "from datetime import date", set()),
        ("domain", "from domain.task import Task", set()),
        ("domain", "import fastapi", {"fastapi"}),
        ("domain", "from application.ports import Tasks", {"application"}),
        ("application", "from domain.task import Task", set()),
        ("application", "from adapters.outbound import db", {"adapters"}),
        ("application", "from config import Settings", {"config"}),
        ("application", "from anthropic import Anthropic", {"anthropic"}),
        ("application", "from fastapi import FastAPI", {"fastapi"}),
        ("application", "from postgrest import APIError", {"postgrest"}),
        ("application", "import jwt", {"jwt"}),
        ("application", "from pywebpush import WebPusher", {"pywebpush"}),
        ("application", "from vercel.schedules import schedule", {"vercel"}),
    ],
)
def test_forbidden_imports_are_detected(
    layer: str, source: str, expected: set[str]
) -> None:
    assert forbidden_imports(layer, source) == expected
