"""The structured diagnosis every diagnoser returns."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Category(StrEnum):
    TEST_FAILURE = "test_failure"
    FLAKY_TEST = "flaky_test"
    DEPENDENCY = "dependency"
    LINT = "lint"
    BUILD = "build"
    INFRA = "infra"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


class Evidence(BaseModel):
    line: int = Field(ge=1, description="1-based line number in the original log")
    text: str


class Diagnosis(BaseModel):
    category: Category
    root_cause: str = Field(min_length=1, max_length=600)
    evidence: list[Evidence] = Field(default_factory=list, max_length=20)
    files: list[str] = Field(default_factory=list, max_length=20)
    confidence: float = Field(ge=0.0, le=1.0)
    suggested_fix: str = Field(default="", max_length=1200)
    diagnoser: str = Field(default="", description="Which diagnoser produced this, e.g. baseline or bedrock")
