"""Tests for script/.lib/symlinks.sh, which finds links a checkout holds as plain files."""

from pathlib import Path
import subprocess

import pytest

LIBRARY = Path(__file__).parents[1] / ".lib" / "symlinks.sh"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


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
def test_a_link_held_as_a_plain_file_is_named_with_its_repair(repository: Path, system_path: str) -> None:
    """The index still says link, which is how any link is found, one a project added included."""
    (repository / "own-link").write_text("target", encoding="utf-8")
    blob = _git(repository, "hash-object", "-w", "own-link")
    _git(repository, "update-index", "--add", "--cacheinfo", f"120000,{blob},own-link")

    assert "rm own-link && git checkout -- own-link" in _report(repository, system_path)


@pytest.mark.unit
def test_real_links_and_ordinary_files_are_not_reported(repository: Path, system_path: str) -> None:
    """A normal checkout produces no output."""
    (repository / "file").write_text("content", encoding="utf-8")
    (repository / "link").symlink_to("file")
    _git(repository, "add", "file", "link")

    assert _report(repository, system_path) == ""
