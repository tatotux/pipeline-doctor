import json

import pytest

from pipeline_doctor import baseline, logs
from pipeline_doctor.schema import Category

from .conftest import all_cases


@pytest.mark.parametrize("case", all_cases(), ids=lambda p: p.name)
def test_baseline_category_matches_label(case):
    label = json.loads((case / "label.json").read_text(encoding="utf-8"))
    result = baseline.diagnose(logs.read(case / "run.log"))
    assert result.category.value == label["category"]


def test_unknown_when_nothing_matches():
    result = baseline.diagnose(logs.parse("all good\nnothing to see"))
    assert result.category is Category.UNKNOWN
    assert result.confidence < 0.2


def test_runner_path_prefix_is_removed_from_files(load_case):
    text, _ = load_case("016-eslint-no-unused-vars")
    result = baseline.diagnose(logs.parse(text))
    assert "src/cart.ts" in result.files
