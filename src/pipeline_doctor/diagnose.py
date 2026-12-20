"""Entry point that picks a diagnoser."""

from __future__ import annotations

from . import baseline, llm
from .guard import ground
from .logs import LogLine
from .schema import Diagnosis


def run(lines: list[LogLine], provider: str = "baseline") -> Diagnosis:
    if provider == "baseline":
        return ground(baseline.diagnose(lines), lines)
    if provider == "bedrock":
        return llm.diagnose(lines, llm.BedrockProvider())
    raise ValueError(f"unknown provider: {provider}")
