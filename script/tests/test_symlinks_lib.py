"""Tests for script/.lib/symlinks.sh, which finds links a checkout holds as plain files."""

from collections.abc import Callable
from pathlib import Path
import subprocess

import pytest

LIBRARY = Path(__file__).parents[1] / ".lib" / "symlinks.sh"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True)


def _report(repo: Path, system_path: str) -> str:
    result = subprocess.run(
        ["bash", "-c", f'set -euo pipefail; source "{LIBRARY}"; report_missing_symlinks'],
        cwd=repo,
        capture_output=True,
        text=True,
        env={"HOME": str(repo), "PATH": system_path},
        check=True,
        timeout=30,
    )
    return result.stdout


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """An empty git repository."""
    _git(tmp_path, "init", "--quiet")
    return tmp_path


@pytest.mark.unit
def test_a_link_held_as_a_plain_file_is_named_with_its_repair(
    repository: Path, system_path: str, record_as_link: Callable[[Path, str], None]
) -> None:
    """The index still says link, which is how any link is found, one a project added included."""
    (repository / "own-link").write_text("target", encoding="utf-8")
    record_as_link(repository, "own-link")

    assert "rm own-link && git checkout -- own-link" in _report(repository, system_path)


@pytest.mark.unit
def test_real_links_and_ordinary_files_are_not_reported(repository: Path, system_path: str) -> None:
    """A normal checkout produces no output."""
    (repository / "file").write_text("content", encoding="utf-8")
    (repository / "link").symlink_to("file")
    _git(repository, "add", "file", "link")

    assert _report(repository, system_path) == ""


@pytest.mark.unit
def test_a_link_replaced_with_other_content_is_left_alone(
    repository: Path, system_path: str, record_as_link: Callable[[Path, str], None]
) -> None:
    """The repair deletes what it names, so a file somebody wrote there is not a placeholder."""
    (repository / "own-link").write_text("target", encoding="utf-8")
    record_as_link(repository, "own-link")
    (repository / "own-link").write_text("my own notes", encoding="utf-8")

    assert _report(repository, system_path) == ""


@pytest.mark.unit
def test_a_path_with_a_space_or_an_umlaut_is_quoted_in_the_repair(
    repository: Path, system_path: str, record_as_link: Callable[[Path, str], None]
) -> None:
    """A project names its own links, and the repair is meant to be pasted."""
    name = "my n\u00f6tes"
    (repository / name).write_text("target", encoding="utf-8")
    record_as_link(repository, name)

    assert "git checkout -- my\\ n" in _report(repository, system_path)
