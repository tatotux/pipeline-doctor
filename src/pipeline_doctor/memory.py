"""Memory of past failures and how they were fixed, searched with BM25.

Each past case is a document made of its failure category, its evidence lines
and its fix summary. A new failure is matched against them by its own evidence,
so the diagnosis can say "this looks like case X, which was fixed by Y".

Lexical BM25 comes first on purpose (see docs/adr/0003): it needs no model,
runs in CI, and sets the floor an embedding retriever has to beat.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .logs import LogLine, parse

_TOKEN = re.compile(r"[a-z][a-z0-9_]+")
_STOPWORDS = {
    "the", "and", "for", "with", "from", "this", "that", "was", "not", "but", "are", "has", "have",
    "error", "errors", "process", "completed", "exit", "code", "run", "group", "endgroup", "in", "of", "to",
}


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in _STOPWORDS]


@dataclass(frozen=True)
class PastFix:
    case_id: str
    category: str
    summary: str
    files: tuple[str, ...]
    text: str  # what is indexed


@dataclass(frozen=True)
class Match:
    fix: PastFix
    score: float


class FixMemory:
    def __init__(self, fixes: list[PastFix], k1: float = 1.5, b: float = 0.75) -> None:
        self.fixes = fixes
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(f.text)) for f in fixes]
        self.lengths = [sum(d.values()) for d in self.docs]
        self.avg_len = (sum(self.lengths) / len(self.lengths)) if fixes else 0.0
        df: Counter[str] = Counter()
        for d in self.docs:
            df.update(d.keys())
        n = len(fixes)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    @classmethod
    def from_cases(cls, cases_dir: str | Path) -> FixMemory:
        """Build memory from case folders that hold run.log, label.json and fix.json."""
        fixes = []
        root = Path(cases_dir)
        if not root.is_dir():
            return cls([])
        for case in sorted(root.iterdir()):
            fix_path, label_path = case / "fix.json", case / "label.json"
            if not (fix_path.exists() and label_path.exists()):
                continue
            label = json.loads(label_path.read_text(encoding="utf-8"))
            fix = json.loads(fix_path.read_text(encoding="utf-8"))
            by_number = {line.number: line.text for line in parse((case / "run.log").read_text(encoding="utf-8"))}
            evidence = " ".join(by_number.get(n, "") for n in label["evidence_lines"])
            text = f"{label['category'].replace('_', ' ')} {evidence} {fix['summary']}"
            fixes.append(PastFix(label["id"], label["category"], fix["summary"], tuple(fix.get("files", [])), text))
        return cls(fixes)

    def search(self, query: str, k: int = 3) -> list[Match]:
        terms = tokenize(query)
        if not terms or not self.fixes:
            return []
        scores = []
        for i, doc in enumerate(self.docs):
            score = 0.0
            for t in set(terms):
                tf = doc.get(t, 0)
                if not tf:
                    continue
                norm = tf + self.k1 * (1 - self.b + self.b * self.lengths[i] / self.avg_len)
                score += self.idf[t] * tf * (self.k1 + 1) / norm
            if score > 0:
                scores.append(Match(self.fixes[i], round(score, 3)))
        return sorted(scores, key=lambda m: m.score, reverse=True)[:k]


def query_for(lines: list[LogLine], evidence_lines: list[int], category: str | None = None, tail: int = 40) -> str:
    """Build a search query from a failure's evidence, or its last lines when there is none."""
    by_number = {line.number: line.text for line in lines}
    picked = [by_number[n] for n in evidence_lines if n in by_number] or [line.text for line in lines[-tail:]]
    prefix = category.replace("_", " ") if category and category != "unknown" else ""
    return f"{prefix} {' '.join(picked)}".strip()
