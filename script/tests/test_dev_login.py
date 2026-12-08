"""script/develop shows the development login to a developer and to nobody else."""

import json
import os
from pathlib import Path
import pty
import subprocess

import pytest

LIB = Path(__file__).parents[1] / ".lib" / "output.sh"
SHOW = 'source "$1" && show_dev_login "$2"'


def _config(tmp_path: Path) -> Path:
    storage = tmp_path / ".storage"
    storage.mkdir()
    (storage / "dev_password").write_text("not-a-real-password\n", encoding="utf-8")
    users = {"data": {"users": [{"username": "dev"}]}}
    (storage / "auth_provider.homeassistant").write_text(json.dumps(users), encoding="utf-8")
    return tmp_path


def _env(**extra: str) -> dict[str, str]:
    return {**{k: v for k, v in os.environ.items() if k not in {"CLAUDECODE", "AI_AGENT"}}, **extra}


def _on_terminal(config: Path, **extra: str) -> str:
    master, slave = pty.openpty()
    try:
        subprocess.run(["bash", "-c", SHOW, "_", LIB, config], stdout=slave, env=_env(**extra), check=True, timeout=30)
        os.set_blocking(master, False)
        try:
            return os.read(master, 4096).decode()
        except BlockingIOError:
            return ""
    finally:
        os.close(slave)
        os.close(master)


@pytest.mark.unit
def test_a_developer_terminal_shows_the_login(tmp_path: Path) -> None:
    """Nobody has to open the password file to sign in to the UI."""
    assert "dev / not-a-real-password" in _on_terminal(_config(tmp_path))


@pytest.mark.unit
@pytest.mark.parametrize("marker", ["CLAUDECODE", "AI_AGENT"])
def test_an_agent_is_not_shown_the_password(tmp_path: Path, marker: str) -> None:
    """Agents are denied the password file, so the start output must not hand it to them."""
    assert _on_terminal(_config(tmp_path), **{marker: "1"}) == ""


@pytest.mark.unit
def test_captured_output_holds_no_password(tmp_path: Path) -> None:
    """A pipe, a preview server's log or CI keeps what it receives."""
    result = subprocess.run(
        ["bash", "-c", SHOW, "_", LIB, _config(tmp_path)],
        capture_output=True,
        text=True,
        env=_env(),
        check=True,
        timeout=30,
    )
    assert result.stdout == ""
