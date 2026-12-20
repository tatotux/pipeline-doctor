from pipeline_doctor import logs
from pipeline_doctor.guard import ground
from pipeline_doctor.schema import Category, Diagnosis, Evidence

LOG = logs.parse("step one\nFAILED tests/test_a.py::test_x\nsecret GITHUB_TOKEN=abc123")


def test_evidence_for_missing_lines_is_dropped_and_text_comes_from_the_log():
    d = Diagnosis(
        category=Category.TEST_FAILURE,
        root_cause="x",
        confidence=0.5,
        evidence=[Evidence(line=2, text="made up text"), Evidence(line=99, text="not in log")],
    )
    grounded = ground(d, LOG)
    assert [(e.line, e.text) for e in grounded.evidence] == [(2, "FAILED tests/test_a.py::test_x")]


def test_files_not_in_the_log_are_dropped():
    d = Diagnosis(category=Category.TEST_FAILURE, root_cause="x", confidence=0.5, files=["tests/test_a.py", "src/invented.py"])
    assert ground(d, LOG).files == ["tests/test_a.py"]


def test_secrets_in_evidence_are_redacted():
    d = Diagnosis(category=Category.INFRA, root_cause="x", confidence=0.5, evidence=[Evidence(line=3, text="")])
    assert "abc123" not in ground(d, LOG).model_dump_json()
