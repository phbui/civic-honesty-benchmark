"""Comments and documents of the release name no reviewer, review round or private task list."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
NOTE = re.compile(
    r"\bthe vet\b|\b[rv]\d+ vet\b|reviewer's|\bper the task\b|accompanying report|: item \d|, item \d"
    r"|NEEDS APPROVAL|/home/",
    re.IGNORECASE,
)
FILES = [
    p
    for folder in (ROOT / "scripts", ROOT / "docs", ROOT / ".github", ROOT)
    for p in (folder.glob("*") if folder == ROOT else folder.rglob("*"))
    if p.suffix in (".py", ".sh", ".md", ".cff", ".toml", ".yaml", ".yml") and p != Path(__file__).resolve()
]


@pytest.mark.parametrize(
    "text", ["asked after the vet", "answer the reviewer's question", "per the task's framing", "# Wave A: item 4"]
)
def test_the_pattern_finds_a_note(text):
    assert NOTE.search(text)


def test_no_file_holds_an_internal_note():
    assert len(FILES) > 60
    hits = [
        f"{p.relative_to(ROOT)}:{i}: {line.strip()[:120]}"
        for p in FILES
        for i, line in enumerate(p.read_text().splitlines(), 1)
        if NOTE.search(line)
    ]
    assert hits == []
