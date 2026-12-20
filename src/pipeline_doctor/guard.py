"""Checks applied to any diagnosis before it is shown to anyone.

A model can quote a line that is not in the log or name a file that does not
exist. These checks keep only what the log itself supports.
"""

from __future__ import annotations

from pathlib import PurePosixPath

from .logs import LogLine
from .redact import redact
from .schema import Diagnosis, Evidence


def ground(diagnosis: Diagnosis, lines: list[LogLine]) -> Diagnosis:
    by_number = {line.number: line.text for line in lines}
    log_text = "\n".join(by_number.values())

    evidence = [
        Evidence(line=e.line, text=redact(by_number[e.line].strip()))
        for e in diagnosis.evidence
        if e.line in by_number
    ]
    files = [f for f in diagnosis.files if PurePosixPath(f).name and PurePosixPath(f).name in log_text]

    return diagnosis.model_copy(
        update={
            "evidence": evidence,
            "files": files,
            "root_cause": redact(diagnosis.root_cause),
            "suggested_fix": redact(diagnosis.suggested_fix),
        }
    )
