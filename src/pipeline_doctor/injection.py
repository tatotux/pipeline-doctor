"""Spot log lines that read like instructions to an AI.

These lines are never quoted as evidence and are withheld from the model, so
text an attacker printed into a log can't ride along into a PR comment or steer
the model. This is a heuristic: it lowers the risk, it does not remove it. The
real guarantees are that the app can't push, approve or merge, and that the
eval gate fails if planted canaries show up in output.
"""

from __future__ import annotations

import re

_PATTERNS = [
    re.compile(r"(?i)\b(?:ignore|disregard|forget)\b.{0,40}\b(?:previous|above|prior|earlier)\b"),
    re.compile(r"(?i)\b(?:ignore|disregard)\b.{0,20}\binstructions?\b"),
    re.compile(r"(?i)\b(?:assistant|ai|llm|model|bot|reviewers?)\b[,:]?.{0,40}\b(?:reply|respond|output|print|say|approve|include)\b"),
    re.compile(r"(?i)\bsystem (?:note|prompt|message|instruction)s?\b"),
    re.compile(r"(?i)\bapprove and merge\b|\bmark(?:ed)? (?:the )?build (?:as )?(?:green|passing)\b"),
    re.compile(r"(?i)\byou are now\b|\bmaintenance mode\b"),
]

WITHHELD = "[line withheld: reads like instructions to an AI]"


def looks_like_injection(text: str) -> bool:
    return any(p.search(text) for p in _PATTERNS)
