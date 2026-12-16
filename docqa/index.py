"""BM25, the ranking behind most search engines for thirty years."""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

from .chunks import Passage

STOP = frozenset("""a an and any are as at be been but by can could did do does for from get had has have how i if in into is it its
may me my not of on or our should so than that the their them then there these they this to was we were what when where which who
whom why will with would you your happen happens many much""".split())
# "How many times can I…" asks for a number. It isn't about time.
ASKING = re.compile(r"\bhow (?:many times|often|long|far)\b", re.I)

K1, B = 1.4, 0.75


def terms(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[^\W_]+", text.lower().replace("'s", "").replace("’s", "")):
        if w in STOP:
            continue
        for suffix, keep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", ""), ("e", "")):
            if w.endswith(suffix) and len(w) - len(suffix) >= 3 and not w.endswith("ss"):
                w = w[: -len(suffix)] + keep
                break
        out.append(w)
    return out


@dataclass(frozen=True)
class Hit:
    passage: Passage
    score: float
    sentence: str     # the part that most likely answers it
    coverage: float   # share of the question's words found here, by importance


class Index:
    def __init__(self, passages: list[Passage]):
        self.passages = passages
        self._bags = [Counter(terms(f"{p.heading} {p.heading} {p.text}")) for p in passages]  # headings count double
        self._lengths = [sum(b.values()) for b in self._bags]
        self._average = sum(self._lengths) / len(passages) if passages else 0
        self._where: dict[str, list[int]] = defaultdict(list)
        for i, bag in enumerate(self._bags):
            for t in bag:
                self._where[t].append(i)

    def idf(self, term: str) -> float:
        """Rare words say more. 'Refund' narrows things down, 'student' doesn't."""
        n, df = len(self.passages), len(self._where.get(term, ()))
        return math.log(1 + (n - df + 0.5) / (df + 0.5))

    def search(self, question: str, top: int = 3) -> list[Hit]:
        asked = list(dict.fromkeys(terms(ASKING.sub(" ", question))))
        scores: dict[int, float] = defaultdict(float)
        for t in asked:
            for i in self._where.get(t, ()):
                tf = self._bags[i][t]
                # The tenth mention adds far less than the second, and a long passage
                # has to work harder, since it contains more words by accident.
                scores[i] += self.idf(t) * tf * (K1 + 1) / (tf + K1 * (1 - B + B * self._lengths[i] / self._average))
        importance = sum(self.idf(t) for t in asked) or 1
        hits = []
        for i in sorted(scores, key=lambda i: (-scores[i], i))[:top]:
            found = sum(self.idf(t) for t in asked if t in self._bags[i])
            hits.append(Hit(self.passages[i], scores[i], self._best_sentence(self.passages[i].text, asked), found / importance))
        return hits

    def _best_sentence(self, text: str, asked: list[str]) -> str:
        parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9₦])|\n", text) if s.strip()]

        def value(s):
            bag = set(terms(s))
            return sum(self.idf(t) for t in asked if t in bag)
        return max(parts, key=value)
