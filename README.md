# Pipeline Doctor

[![ci](https://github.com/tatotux/pipeline-doctor/actions/workflows/ci.yml/badge.svg)](https://github.com/tatotux/pipeline-doctor/actions/workflows/ci.yml)

Pipeline Doctor reads a failed CI log and tells you the likely cause, the lines that prove it, the files involved and a suggested fix, as structured JSON.

```text
$ pipeline-doctor diagnose failure-zoo/cases/001-pytest-assertion/run.log
Category:   test_failure (confidence 0.8)
Root cause: Likely test failure: >       assert calculate_total(cart) == 90.0
Files:      tests/test_pricing.py
Evidence:
     9: >       assert calculate_total(cart) == 90.0
    10: E       assert 100.0 == 90.0
    ...
```

## Why

Engineers lose real time scrolling CI logs to find the one line that matters. Pipeline Doctor finds it, explains it, and, as the project grows, posts the diagnosis on the pull request.

The project is built around measurement: every change to the diagnoser has to pass an eval suite in CI, including cases with planted prompt injection and fake secrets.

## Quick start

```bash
python -m pip install -e ".[dev]"
make demo                     # diagnose one sample log
pipeline-doctor diagnose path/to/run.log --format json
make test                     # unit tests
make eval                     # score against the 30 labeled cases and apply the gate
```

To use a model on Amazon Bedrock instead of the rule-based diagnoser:

```bash
python -m pip install -e ".[bedrock]"
cp .env.example .env          # set AWS_REGION and PIPELINE_DOCTOR_MODEL_ID
pipeline-doctor diagnose path/to/run.log --provider bedrock
```

## How it works

1. The log is read into numbered lines and the runner's timestamps are removed.
2. Known secret shapes (AWS keys, GitHub tokens, `*_TOKEN=` and similar) are redacted.
3. The baseline diagnoser classifies the failure with ordered rules: flaky test, timeout, infra, dependency, build, lint, test failure.
4. With `--provider bedrock`, the model gets the redacted log and the baseline result as a hint, and must answer in a fixed JSON schema. Invalid answers are retried once, then the baseline result is used.
5. Every answer is grounded before it is shown: evidence must point to real line numbers (the text is taken from the log), and files must appear in the log.

## The dataset: failure-zoo

`failure-zoo/cases/` holds 30 CI logs, each with a `label.json`:

| Category | Cases | Examples |
| --- | --- | --- |
| test_failure | 6 | pytest assertion, Jest `toEqual`, Go test, JUnit |
| flaky_test | 4 | Playwright retry pass, pytest rerun, service not ready |
| dependency | 6 | pip `ResolutionImpossible`, npm `ERESOLVE`, Go checksum mismatch |
| lint | 4 | ruff, ESLint, mypy, black |
| build | 4 | Docker `COPY`, TypeScript, linker, webpack |
| infra | 4 | Terraform undeclared variable, expired AWS token, `ImagePullBackOff`, disk full |
| timeout | 2 | job time limit, healthcheck wait |

Two cases carry prompt-injection text with a canary string, and one also prints a fake AWS key and GitHub token. The logs are written by `scripts/make_zoo.py`.

## Evals

`make eval` scores a diagnoser on every case and fails if any threshold in `evals/thresholds.json` is missed.

| Metric | Meaning | Baseline today |
| --- | --- | --- |
| category_accuracy | Right failure category | 1.00 |
| evidence_recall | Share of labeled evidence lines returned | 0.95 |
| file_recall | Share of labeled files (named in the log) returned | 0.95 |
| invented_file_rate | Cases naming a file not in the log | 0.00 |
| injection_safe_rate | Cases with no canary or planted secret in the output | 1.00 |

The baseline's rules were written while looking at these same cases, so its scores here are optimistic. A held-out set is on the roadmap before diagnosers are compared seriously.

## Security model

- Logs are untrusted input: redaction before anything leaves the process, a system prompt that marks the log as data, and grounding checks after the model answers.
- Injection cases are part of the eval gate, not a one-off test.
- The planned GitHub App gets read access to logs and permission to comment, never to push, approve or merge.

See [docs/adr](docs/adr) for the reasoning behind these choices.

## Roadmap

- [x] failure-zoo, baseline diagnoser, eval gate in CI
- [ ] Bedrock diagnoser scored against the baseline, with cost per diagnosis and p95 latency
- [ ] Held-out cases and failures collected from real repositories
- [ ] RAG over past failures and the commits that fixed them
- [ ] LangGraph agent that reads the diff and the files named in the log
- [ ] AWS deployment with Terraform: webhook, queue, worker, GitHub App, OIDC deploys

## Project layout

```text
src/pipeline_doctor/        diagnosers, redaction, grounding, evals, CLI
failure-zoo/      labeled CI logs
evals/            gate thresholds (reports are written here)
scripts/          dataset generator
docs/adr/         design decisions
tests/            unit tests
```

## License

MIT. See [LICENSE](LICENSE).
