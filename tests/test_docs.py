"""Documentation checks: every relative Markdown link must point to a real file.

Covers the project's own Markdown files. It skips docs/reference/ and private/
(git-ignored) and web links.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKIP = {"private", "reference", ".venv", ".pytest_cache"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")

MARKDOWN = sorted(p for p in ROOT.rglob("*.md") if not SKIP & set(p.relative_to(ROOT).parts))


def _relative_links(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)  # ignore code blocks
    links = (m.split("#")[0] for m in LINK.findall(text))
    return [l for l in links if l and not re.match(r"^[a-z]+:", l)]


def test_markdown_files_found():
    names = {p.name for p in MARKDOWN}
    assert {"README.md", "PROJECT_STATUS.md", "CODEX_REVIEW_HANDOVER.md"} <= names


@pytest.mark.parametrize("path", MARKDOWN, ids=lambda p: str(p.relative_to(ROOT)))
def test_relative_links_resolve(path):
    broken = [l for l in _relative_links(path) if not (path.parent / l).exists()]
    assert not broken, f"Broken links in {path.relative_to(ROOT)}: {broken}"
