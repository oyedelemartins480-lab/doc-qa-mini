"""Cut documents into passages that remember where they came from."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Passage:
    source: str
    line: int       # where it starts, so a person can go and check
    heading: str
    text: str


def split(text: str, source: str, size: int = 90) -> list[Passage]:
    """Whole paragraphs, joined until about `size` words. Never across a heading,
    because the sentence before a new heading is about something else."""
    passages: list[Passage] = []
    heading, block, start, count = "", [], 0, 0

    def flush():
        nonlocal block, count
        if block:
            passages.append(Passage(source, start, heading, "\n".join(block)))
        block, count = [], 0

    paragraph: list[str] = []
    begin = 0

    def end_paragraph():
        nonlocal paragraph, start, count
        if not paragraph:
            return
        joined, words = " ".join(paragraph), sum(len(p.split()) for p in paragraph)
        if block and count + words > size:
            flush()
        if not block:
            start = begin
        block.append(joined)
        count += words
        paragraph = []

    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if m := re.match(r"#{1,6}\s+(.+)", line):
            end_paragraph(); flush()
            heading = m.group(1).strip("# ")
        elif not line:
            end_paragraph()
        else:
            if re.match(r"(?:[-*+]|\d+[.)])\s", line):
                end_paragraph()  # each list item can be its own answer
            if not paragraph:
                begin = number
            paragraph.append(line)
    end_paragraph(); flush()
    return passages


def read(paths: list[Path]) -> list[Passage]:
    files: list[Path] = []
    for p in paths:
        files += sorted(f for f in p.rglob("*") if f.suffix.lower() in (".md", ".txt")) if p.is_dir() else [p]
    return [c for f in files for c in split(f.read_text(encoding="utf-8"), str(f))]
