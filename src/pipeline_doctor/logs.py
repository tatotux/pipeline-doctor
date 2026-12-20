"""Read CI logs into numbered lines, without the runner's timestamps."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z\s?")


@dataclass(frozen=True)
class LogLine:
    number: int  # 1-based, matches the original file
    text: str


def parse(text: str) -> list[LogLine]:
    return [LogLine(i, _TIMESTAMP.sub("", raw)) for i, raw in enumerate(text.splitlines(), start=1)]


def read(path: str | Path) -> list[LogLine]:
    return parse(Path(path).read_text(encoding="utf-8", errors="replace"))


def tail_window(lines: list[LogLine], max_lines: int = 400) -> list[LogLine]:
    """Keep the end of a long log, where failures almost always are."""
    return lines[-max_lines:]
