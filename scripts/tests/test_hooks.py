import os
import shutil
import subprocess
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parents[2] / ".githooks"


class Repository:
    """A temporary repository with the hooks and a gitleaks that finds nothing."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder / "repository"
        self.folder.mkdir()
        programs = folder / "programs"
        programs.mkdir()
        gitleaks = programs / "gitleaks"
        gitleaks.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
        gitleaks.chmod(0o755)
        self.environment = os.environ | {
            "PATH": f"{programs}{os.pathsep}{os.environ['PATH']}",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        }
        self.git("init", "--quiet")
        hooks = self.folder / ".git" / "hooks"
        shutil.copytree(HOOKS, hooks, dirs_exist_ok=True)
        self.write(".git/info/exclude", ".private-words\n")
        self.write(".private-words", "# My data\r\n\r\nJane Peñá\r\n  555 0100 \r\n")

    def git(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *arguments],
            cwd=self.folder,
            env=self.environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def write(self, name: str, text: str) -> None:
        (self.folder / name).write_text(text, encoding="utf-8", newline="")

    def commit(self, message: str = "text") -> subprocess.CompletedProcess[str]:
        self.git("add", "--all")
        return self.git("commit", "-m", message)


@pytest.fixture
def repository(tmp_path: Path) -> Repository:
    return Repository(tmp_path)


def test_a_commit_without_private_words_is_created(repository: Repository) -> None:
    repository.write("a.txt", "Jane\n555\n")
    result = repository.commit()
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("text", ["Jane Peñá", "by JANE PEÑÁ.", "tel:555 0100"])
def test_a_private_word_in_a_file_is_rejected_without_showing_it(
    repository: Repository, text: str
) -> None:
    repository.write("a.txt", f"first\n{text}\n")
    result = repository.commit()
    assert result.returncode != 0
    assert "a.txt:2" in result.stderr
    assert text not in result.stderr


def test_a_private_word_in_the_name_of_a_file_is_rejected(
    repository: Repository,
) -> None:
    repository.write("call 555 0100.txt", "text\n")
    assert "files" in repository.commit().stderr


def test_a_private_word_in_the_message_is_rejected(repository: Repository) -> None:
    repository.write("a.txt", "text\n")
    result = repository.commit("docs: ask jane peñá")
    assert result.returncode != 0
    assert "message" in result.stderr


@pytest.mark.parametrize("content", [None, "", "# Only a comment\n\n"])
def test_a_missing_or_empty_list_rejects_the_commit(
    repository: Repository, content: str | None
) -> None:
    if content is None:
        (repository.folder / ".private-words").unlink()
    else:
        repository.write(".private-words", content)
    repository.write("a.txt", "text\n")
    result = repository.commit()
    assert result.returncode != 0
    assert "missing or empty" in result.stderr
