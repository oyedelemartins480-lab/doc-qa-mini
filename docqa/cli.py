"""Command line entry point."""
from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path

from .chunks import read
from .index import Index
from .llm import LlmError, ask, bad_citations

ENOUGH = 0.5  # below this, too little of the question was found to claim an answer


def answer(index: Index, question: str, top: int, use_llm: bool) -> bool:
    hits = index.search(question, top)
    if not hits or hits[0].coverage < ENOUGH:
        print("Not in the documents, as far as I can find.")
        if hits:
            print(f"Closest: {hits[0].passage.source}:{hits[0].passage.line}, {hits[0].passage.heading or 'no heading'}")
        return False
    if use_llm:
        text = ask(question, hits)
        print(textwrap.fill(text, 88))
        if made_up := bad_citations(text, len(hits)):
            print(f"\nCareful: it cites passage {made_up}, which doesn't exist.", file=sys.stderr)
    else:
        print(textwrap.fill(hits[0].sentence, 88))
    print()
    for i, h in enumerate(hits, 1):
        print(f"  [{i}] {h.passage.source}:{h.passage.line}" + (f"  {h.passage.heading}" if h.passage.heading else ""))
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="docqa", description="Ask your documents a question.")
    ap.add_argument("paths", nargs="+", type=Path, help=".md or .txt files, or folders of them")
    ap.add_argument("-q", "--question", help="leave out to ask several, one per line")
    ap.add_argument("-n", "--top", type=int, default=3, help="passages to use")
    ap.add_argument("--llm", action="store_true", help="have a language model write the answer")
    a = ap.parse_args(argv)
    try:
        index = Index(read(a.paths))
        if not index.passages:
            raise OSError("no text found")
        if a.question:
            return 0 if answer(index, a.question, a.top, a.llm) else 1
        for line in sys.stdin:
            if line.strip():
                print(f"\n> {line.strip()}")
                answer(index, line, a.top, a.llm)
    except (OSError, UnicodeDecodeError, LlmError) as err:
        print(f"docqa: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
