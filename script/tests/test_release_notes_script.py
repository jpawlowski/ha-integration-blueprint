"""Tests for script/release-notes, which picks the commits the rewritten notes cover."""

import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).parents[2]
PR_BODY = """:robot: I have created a release *beep* *boop*
---


## [{version}](https://github.com/owner/repo/compare/v1.1.0-beta.1...v{version}) (2026-12-29)

---
This PR was generated with [Release Please](https://github.com/googleapis/release-please).
"""


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=Dev", "-c", "user.email=dev@example.com", *args], cwd=repo, check=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """An integration with a final release, a beta after it and one commit since."""
    repo = tmp_path / "repo"
    shutil.copytree(ROOT / "script", repo / "script", ignore=shutil.ignore_patterns("tests", "hooks", "__pycache__"))
    shutil.copy(ROOT / "release-please-config.json", repo)
    manifest = repo / "custom_components" / "demo" / "manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"domain": "demo", "name": "Demo", "version": "1.1.0-beta.1"}), encoding="utf-8")
    _git(repo, "init", "--quiet")
    _git(repo, "add", ".")
    for subject, tag in (
        ("feat: first release", "v1.0.0"),
        ("feat: shipped in the beta", "v1.1.0-beta.1"),
        ("chore: after the beta", None),
    ):
        _git(repo, "commit", "--quiet", "--allow-empty", "-m", subject)
        if tag:
            _git(repo, "tag", tag)
    return repo


@pytest.mark.parametrize(("version", "covers_the_beta"), [("1.1.0", True), ("1.1.0-beta.2", False)])
def test_the_prompt_starts_at_the_last_final_release_for_a_final_version(
    repo: Path, tmp_path: Path, version: str, covers_the_beta: bool
) -> None:
    """release-please reaches back to the last beta only, so its own notes miss what the betas shipped."""
    pull_requests = tmp_path / "pull-requests.json"
    pull_requests.write_text(json.dumps([{"number": 7, "body": PR_BODY.format(version=version)}]), encoding="utf-8")
    stubs = tmp_path / "bin"
    stubs.mkdir()
    gh = stubs / "gh"
    gh.write_text(f'#!/bin/sh\n[ "$1" = auth ] || cat "{pull_requests}"\n', encoding="utf-8")
    gh.chmod(0o755)

    result = subprocess.run(
        ["bash", "script/release-notes", "--prompt"],
        cwd=repo,
        env={**os.environ, "PATH": f"{stubs}:{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        check=True,
    )

    prompt = Path(result.stdout.strip()).read_text(encoding="utf-8")
    assert "chore: after the beta" in prompt
    assert ("feat: shipped in the beta" in prompt) is covers_the_beta
    assert "feat: first release" not in prompt
