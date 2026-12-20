import json
from pathlib import Path

import pytest

CASES = Path(__file__).resolve().parent.parent / "failure-zoo" / "cases"


def all_cases():
    return sorted(p for p in CASES.iterdir() if (p / "label.json").exists())


@pytest.fixture
def load_case():
    def _load(case_id: str):
        case = CASES / case_id
        return (case / "run.log").read_text(encoding="utf-8"), json.loads((case / "label.json").read_text(encoding="utf-8"))

    return _load
