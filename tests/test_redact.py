from pipeline_doctor.redact import REDACTED, redact


def test_aws_key_and_github_token_are_removed():
    text = "env: AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE GITHUB_TOKEN=ghp_" + "a1B2c3" * 6
    out = redact(text)
    assert "AKIAIOSFODNN7EXAMPLE" not in out
    assert "ghp_" not in out
    assert out.count(REDACTED) == 2


def test_named_secret_assignments_are_removed():
    assert redact("DB_PASSWORD=hunter2 user=app") == f"DB_PASSWORD={REDACTED} user=app"
    assert redact('api_key: "abc123"') == f"api_key: {REDACTED}"


def test_ordinary_lines_are_untouched():
    line = "FAILED tests/test_pricing.py::test_apply_discount - assert 100.0 == 90.0"
    assert redact(line) == line
