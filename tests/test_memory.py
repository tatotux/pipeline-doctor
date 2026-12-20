from pipeline_doctor import logs
from pipeline_doctor.memory import FixMemory, PastFix, query_for, tokenize

from .conftest import CASES


def _fix(case_id, text):
    return PastFix(case_id, "build", "fixed it", (), text)


def test_tokenize_drops_noise_words_and_numbers():
    assert tokenize("ERROR: Process completed with exit code 1. ModuleNotFoundError httpx") == ["modulenotfounderror", "httpx"]


def test_search_ranks_the_closest_document_first():
    memory = FixMemory([_fix("a", "docker copy failed file not found"), _fix("b", "eslint unused variable"), _fix("c", "terraform undeclared variable")])
    assert [m.fix.case_id for m in memory.search("COPY failed: file not found in build context", k=2)][0] == "a"


def test_no_match_returns_nothing():
    memory = FixMemory([_fix("a", "docker copy failed")])
    assert memory.search("completely unrelated words") == []


def test_missing_folder_gives_empty_memory(tmp_path):
    assert FixMemory.from_cases(tmp_path / "nope").search("anything") == []


def test_memory_loads_every_dev_case():
    memory = FixMemory.from_cases(CASES)
    assert len(memory.fixes) == 30
    assert all(f.summary for f in memory.fixes)


def test_query_falls_back_to_the_log_tail_without_evidence():
    lines = logs.parse("a\nb\nfinal failure line")
    assert query_for(lines, [], "unknown").endswith("final failure line")
    assert query_for(lines, [3], "build_error") == "build error final failure line"
