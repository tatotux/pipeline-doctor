.PHONY: install test lint eval zoo demo

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest -q

lint:
	ruff check .

eval:
	pipeline-doctor eval --thresholds evals/thresholds.json --report evals/report.md --json evals/results.json

zoo:
	python scripts/make_zoo.py

demo:
	pipeline-doctor diagnose failure-zoo/cases/001-pytest-assertion/run.log
