from pathlib import Path

import pytest

import check


@pytest.fixture(autouse=True)
def correct_repository(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Simulate Git, so that the tests do not depend on this copy."""
    answers = {"ls-files": "README.md\napi/.env.example", "config": ".githooks"}
    monkeypatch.setattr(check, "git", lambda *arguments: answers[arguments[0]])
    monkeypatch.delenv("CI", raising=False)
    return answers


def test_a_correct_repository_passes() -> None:
    assert check.check_repository() == []


@pytest.mark.parametrize("name", [".env", "api/.env", "web/.env.production"])
def test_a_stored_environment_file_fails(
    correct_repository: dict[str, str], name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    correct_repository["ls-files"] = f"README.md\n{name}"
    assert check.check_repository() == ["environment files"]
    assert name in capsys.readouterr().out


def test_a_copy_without_the_hook_fails_and_says_how_to_turn_it_on(
    correct_repository: dict[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    correct_repository["config"] = ""
    assert check.check_repository() == ["commit hook"]
    assert "git config core.hooksPath .githooks" in capsys.readouterr().out


def test_the_hook_is_not_required_in_github(
    correct_repository: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    correct_repository["config"] = ""
    monkeypatch.setenv("CI", "true")
    assert check.check_repository() == []


def test_a_destructive_migration_gives_its_file_and_line(tmp_path: Path) -> None:
    (tmp_path / "1_old.sql").write_text("select 1;\ndrop table a;", encoding="utf-8")
    (tmp_path / "2_new.sql").write_text(
        "-- destructive: not used\ndrop table b;", encoding="utf-8"
    )
    assert check.destructive_migrations(tmp_path) == [
        "1_old.sql:2: deletes a table or a schema"
    ]
