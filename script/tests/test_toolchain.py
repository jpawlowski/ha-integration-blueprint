"""Tests for script/setup/toolchain, which installs the tools mise.toml pins."""

import os
from pathlib import Path
import shutil
import subprocess

import pytest

SCRIPT_DIR = Path(__file__).parents[1]


@pytest.mark.unit
def test_own_machine_without_mise_falls_back_to_path(tmp_path: Path, system_path: str) -> None:
    """Outside an environment the project owns, a missing mise is reported, not installed."""
    repo = tmp_path / "repository"
    (repo / "script" / "setup").mkdir(parents=True)
    (repo / "script" / ".lib").mkdir()
    shutil.copy(SCRIPT_DIR / "setup" / "toolchain", repo / "script" / "setup" / "toolchain")
    for library in ("output.sh", "download.sh"):
        shutil.copy(SCRIPT_DIR / ".lib" / library, repo / "script" / ".lib" / library)
    (repo / "mise.toml").write_text('min_version = "2026.10.22"\n', encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if key not in {"REMOTE_CONTAINERS", "CODESPACES"}}
    env.update({"HOME": str(tmp_path), "PATH": system_path, "MISE_DATA_DIR": str(tmp_path / "mise")})
    env.pop("CLAUDE_CODE_REMOTE", None)

    result = subprocess.run(
        ["bash", "script/setup/toolchain"], cwd=repo, capture_output=True, text=True, env=env, check=False
    )

    assert result.returncode == 0, result.stderr
    assert "mise not found" in result.stdout + result.stderr
    assert not (tmp_path / ".local" / "bin" / "mise").exists()


def _repository(tmp_path: Path, min_version: str) -> Path:
    """A repository holding only what script/setup/toolchain reads."""
    repo = tmp_path / "repository"
    (repo / "script" / "setup").mkdir(parents=True)
    (repo / "script" / ".lib").mkdir()
    shutil.copy(SCRIPT_DIR / "setup" / "toolchain", repo / "script" / "setup" / "toolchain")
    for library in ("output.sh", "download.sh"):
        shutil.copy(SCRIPT_DIR / ".lib" / library, repo / "script" / ".lib" / library)
    (repo / "mise.toml").write_text(f'min_version = "{min_version}"\n', encoding="utf-8")
    return repo


def _fake_mise(directory: Path, version: str) -> Path:
    """A mise that reports one version and accepts every subcommand, so no release is downloaded."""
    directory.mkdir(parents=True, exist_ok=True)
    binary = directory / "mise"
    binary.write_text(
        "#!/usr/bin/env bash\n"
        'if [[ ${1:-} == "--version" ]]; then\n'
        f'    echo "{version} linux-x64 (2026-01-01)"\n'
        "    exit 0\n"
        "fi\n"
        'if [[ ${1:-} == "env" ]]; then\n'
        '    echo "export STUB_MISE_ENV=1"\n'
        "    exit 0\n"
        "fi\n"
        'echo "$*" >>"${STUB_MISE_LOG:?}"\n',
        encoding="utf-8",
    )
    binary.chmod(0o755)
    return binary


def _environment(tmp_path: Path, repo: Path, system_path: str, mise_dir: Path | None) -> dict[str, str]:
    """The environment of someone's own machine, with the fake mise on PATH when there is one."""
    env = {key: value for key, value in os.environ.items() if key not in {"REMOTE_CONTAINERS", "CODESPACES"}}
    path = f"{mise_dir}:{system_path}" if mise_dir is not None else system_path
    env.update(
        {
            "HOME": str(tmp_path),
            "PATH": path,
            "MISE_DATA_DIR": str(tmp_path / "mise"),
            "STUB_MISE_LOG": str(repo / "mise-calls"),
        }
    )
    env.pop("CLAUDE_CODE_REMOTE", None)
    return env


@pytest.mark.unit
def test_outdated_mise_is_reported_on_your_own_machine(tmp_path: Path, system_path: str) -> None:
    """An installed mise below min_version is named in the warning, and nothing is downloaded.

    2026.9.1 against a required 2026.12.3 is the case a string comparison gets backwards: "9" sorts above "1", so a
    naive check would call the older mise current and leave `mise install` to fail with its own error instead.
    """
    repo = _repository(tmp_path, "2026.12.3")
    mise_dir = tmp_path / "stub-bin"
    _fake_mise(mise_dir, "2026.9.1")

    result = subprocess.run(
        ["bash", "script/setup/toolchain"],
        cwd=repo,
        capture_output=True,
        text=True,
        env=_environment(tmp_path, repo, system_path, mise_dir),
        check=False,
    )

    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert "2026.9.1 is older than the 2026.12.3" in output
    assert not (tmp_path / ".local" / "bin" / "mise").exists()
    assert not (repo / "mise-calls").exists(), "no subcommand should run against an unusable mise"


@pytest.mark.unit
def test_current_mise_installs_the_tools(tmp_path: Path, system_path: str) -> None:
    """A mise at or above min_version is left alone and goes straight to installing the tools."""
    repo = _repository(tmp_path, "2026.12.3")
    mise_dir = tmp_path / "stub-bin"
    _fake_mise(mise_dir, "2026.12.4")

    result = subprocess.run(
        ["bash", "script/setup/toolchain"],
        cwd=repo,
        capture_output=True,
        text=True,
        env=_environment(tmp_path, repo, system_path, mise_dir),
        check=False,
    )

    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert "is older than" not in output
    assert "install --yes" in (repo / "mise-calls").read_text(encoding="utf-8")
