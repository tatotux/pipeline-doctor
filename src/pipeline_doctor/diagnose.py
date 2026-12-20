"""Entry point that picks a diagnoser and attaches similar past fixes."""

from __future__ import annotations

from . import baseline, llm
from .guard import ground
from .logs import LogLine
from .memory import FixMemory, query_for
from .schema import Diagnosis, SimilarFix


def similar_fixes(lines: list[LogLine], memory: FixMemory | None, diagnosis: Diagnosis, k: int = 3) -> list[SimilarFix]:
    if memory is None:
        return []
    query = query_for(lines, [e.line for e in diagnosis.evidence], diagnosis.category.value)
    return [SimilarFix(case_id=m.fix.case_id, score=m.score, summary=m.fix.summary, files=list(m.fix.files)) for m in memory.search(query, k)]


def run(lines: list[LogLine], provider: str = "baseline", memory: FixMemory | None = None) -> Diagnosis:
    if provider == "baseline":
        result = ground(baseline.diagnose(lines), lines)
        return result.model_copy(update={"similar": similar_fixes(lines, memory, result)})
    if provider == "bedrock":
        hint = ground(baseline.diagnose(lines), lines)
        similar = similar_fixes(lines, memory, hint)
        result = llm.diagnose(lines, llm.BedrockProvider(), similar=similar)
        return result.model_copy(update={"similar": similar})
    raise ValueError(f"unknown provider: {provider}")
