"""Tests for script/.lib/markdown_ignore.sh, the project's own Markdown ignores."""

from pathlib import Path
import subprocess

import pytest

LIB = Path(__file__).parents[1] / ".lib" / "markdown_ignore.sh"


def _load(tmp_path: Path, patterns: str | None, *files: str) -> list[str]:
    """Source the library in tmp_path and return the two glob lists and the filtered file names, one per line."""
    if patterns is not None:
        (tmp_path / ".config").mkdir()
        (tmp_path / ".config" / "markdown-ignore").write_text(patterns, encoding="utf-8")
    script = (
        f'source "{LIB}"; printf "%s\\n" "${{MARKDOWN_PRETTIER_IGNORE[@]}}" ---; '
        'printf "%s\\n" "${MARKDOWN_LINT_IGNORE[@]}" ---; markdown_ignore_filter "$@"; printf "%s\\n" "${MARKDOWN_FILES[@]}"'
    )
    result = subprocess.run(
        ["bash", "-c", script, "--", *files], cwd=tmp_path, capture_output=True, text=True, check=True
    )
    return [line for line in result.stdout.splitlines() if line]


@pytest.mark.unit
def test_without_the_file_nothing_is_ignored(tmp_path: Path) -> None:
    """A repository that never created the file formats and lints everything as before."""
    assert _load(tmp_path, None, "README.md", "docs/user/a.md") == ["---", "---", "README.md", "docs/user/a.md"]


@pytest.mark.unit
def test_patterns_become_exclusion_globs_and_filter_file_names(tmp_path: Path) -> None:
    """Directories, anchored paths and bare names follow gitignore; comments and negations are skipped."""
    patterns = "# MDX site\ndocs/user/\nNOTES.md\nlegacy/\n!docs/user/keep.md\n\n"
    files = ("README.md", "docs/user/a.md", "docs/a/NOTES.md", "NOTES.md", "docs/legacy/b.md", "docs/dev/c.md")

    lines = _load(tmp_path, patterns, *files)

    assert lines == [
        "!docs/user/**",
        "!**/NOTES.md",
        "!**/legacy/**",
        "---",
        "#docs/user/**",
        "#**/NOTES.md",
        "#**/legacy/**",
        "---",
        "README.md",
        "docs/dev/c.md",
    ]
