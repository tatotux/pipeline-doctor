.PHONY: install test lint eval eval-dev eval-holdout zoo demo

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest -q

lint:
	ruff check .

eval: eval-dev eval-holdout

eval-dev:
	pipeline-doctor eval --cases failure-zoo/cases --thresholds evals/thresholds.json --section dev --report evals/report-dev.md --json evals/results-dev.json

eval-holdout:
	pipeline-doctor eval --cases failure-zoo/holdout --thresholds evals/thresholds.json --section holdout --report evals/report-holdout.md --json evals/results-holdout.json

zoo:
	python scripts/make_zoo.py

demo:
	pipeline-doctor diagnose failure-zoo/holdout/h13-go-test-with-injection/run.log
