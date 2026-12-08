"""Codex truncates project instructions at project_doc_max_bytes, so AGENTS.md has to fit in every limit set here."""

from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).parents[2]


def _limit(path: str) -> int:
    return tomllib.loads((ROOT / path).read_text(encoding="utf-8"))["project_doc_max_bytes"]


def test_agents_md_fits_the_codex_limit() -> None:
    """A longer AGENTS.md would lose its end in Codex."""
    assert (ROOT / "AGENTS.md").stat().st_size <= _limit(".codex/config.toml")


def test_the_container_and_the_review_use_the_same_limit() -> None:
    """The limit is written three times, because no one place reaches a trusted project and an untrusted one."""
    limit = _limit(".codex/config.toml")
    assert _limit(".devcontainer/codex/config.toml") == limit
    library = (ROOT / "script/.lib/agent_cli.sh").read_text(encoding="utf-8")
    assert re.findall(r"project_doc_max_bytes=(\d+)", library) == [str(limit)]
