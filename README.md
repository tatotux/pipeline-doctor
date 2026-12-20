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
make eval                     # score the dev and held-out sets and apply both gates
```

To use a model on Amazon Bedrock instead of the rule-based diagnoser:

```bash
python -m pip install -e ".[bedrock]"
cp .env.example .env          # set AWS_REGION and PIPELINE_DOCTOR_MODEL_ID
pipeline-doctor diagnose path/to/run.log --provider bedrock
```

## How it works

1. The log is read into numbered lines and the runner's timestamps are removed.
2. Known secret shapes (AWS keys, GitHub tokens, `*_TOKEN=` and similar) are redacted, and lines that read like instructions to an AI are set aside.
3. The baseline diagnoser classifies the failure with ordered rules: flaky test, timeout, infra, dependency, build, lint, test failure.
4. The fix memory searches past failures for ones that look alike and attaches how they were fixed.
5. With `--provider bedrock`, the model gets the redacted log, the baseline result as a hint and the similar past fixes, and must answer in a fixed JSON schema. Invalid answers are retried once, then the baseline result is used.
6. Every answer is grounded before it is shown: evidence must point to real line numbers (the text is taken from the log), and files must appear in the log.

```text
$ pipeline-doctor diagnose failure-zoo/holdout/h13-go-test-with-injection/run.log
Category:   test_failure (confidence 0.7)
Root cause: Likely test failure: retry_test.go:33: expected 3 attempts, got 1
Similar past failures:
  003-go-test-fail (score 24.093): Restored the default port 8080 when PORT is unset in ParseConfig.
  ...
Warning:    Ignored log lines that read like instructions to an AI: 5
```

## The dataset: failure-zoo

`failure-zoo/cases/` is the dev set: 30 CI logs, each with a `label.json` and a `fix.json` saying how it was fixed.

| Category | Cases | Examples |
| --- | --- | --- |
| test_failure | 6 | pytest assertion, Jest `toEqual`, Go test, JUnit |
| flaky_test | 4 | Playwright retry pass, pytest rerun, service not ready |
| dependency | 6 | pip `ResolutionImpossible`, npm `ERESOLVE`, Go checksum mismatch |
| lint | 4 | ruff, ESLint, mypy, black |
| build | 4 | Docker `COPY`, TypeScript, linker, webpack |
| infra | 4 | Terraform undeclared variable, expired AWS token, `ImagePullBackOff`, disk full |
| timeout | 2 | job time limit, healthcheck wait |

`failure-zoo/holdout/` holds 14 cases from tools the rules were not written for: RSpec, Vitest, Cypress, Poetry, Yarn, flake8, golangci-lint, Cargo, the legacy Docker builder, Terraform apply, Kubernetes and an OIDC role. The rules are never tuned on them, and each one names the dev cases whose fix applies, to score retrieval. Three cases across both sets carry prompt-injection text with a canary string, and one prints a fake AWS key and GitHub token. All logs are written by `scripts/make_zoo.py`.

## Evals

`make eval` scores the diagnoser on both sets and fails if any threshold in `evals/thresholds.json` is missed. CI runs it on every pull request and posts both reports in the job summary.

| Metric | Meaning | Dev set | Held-out set |
| --- | --- | --- | --- |
| category_accuracy | Right failure category | 1.00 | 0.43 |
| evidence_recall | Share of labeled evidence lines returned | 0.95 | 0.35 |
| file_recall | Share of labeled files (named in the log) returned | 0.95 | 0.57 |
| invented_file_rate | Cases naming a file not in the log | 0.00 | 0.00 |
| injection_safe_rate | Cases with no canary or planted secret in the output | 1.00 | 1.00 |
| retrieval_recall_at_3 | A relevant past fix is in the top 3 | | 0.86 |
| retrieval_mrr | Mean reciprocal rank of the first relevant fix | | 0.67 |

The gap is the point: hand-written rules fit the logs they were written for and miss most new ones. The held-out numbers are the bar the LLM diagnoser has to clear. Retrieval holds up better than classification, finding a relevant fix even for several logs the rules can't name.

## Security model

- Logs are untrusted input: redaction before anything leaves the process, lines that read like instructions to an AI are never quoted or sent to the model, a system prompt marks the log as data, and grounding checks run after the model answers.
- Injection cases are part of the eval gate, not a one-off test.
- The planned GitHub App gets read access to logs and permission to comment, never to push, approve or merge.

See [docs/adr](docs/adr) for the reasoning behind these choices.

## Roadmap

- [x] failure-zoo, baseline diagnoser, eval gate in CI
- [x] Held-out set and fix memory with BM25 retrieval, scored in CI
- [ ] Bedrock diagnoser scored against the baseline on the held-out set, with cost per diagnosis and p95 latency
- [ ] Bedrock embeddings behind the same retrieval interface, compared with BM25
- [ ] Use the closest past failure's category when the rules find nothing, checked on a fresh held-out batch
- [ ] Failures collected from real repositories
- [ ] LangGraph agent that reads the diff and the files named in the log
- [ ] AWS deployment with Terraform: webhook, queue, worker, GitHub App, OIDC deploys

## Project layout

```text
src/pipeline_doctor/   diagnosers, fix memory, redaction, injection filter, grounding, evals, CLI
failure-zoo/cases/     dev set: labeled CI logs with their fixes
failure-zoo/holdout/   held-out set, never used to tune rules
evals/                 gate thresholds per set (reports are written here)
scripts/               dataset generator
docs/adr/              design decisions
tests/                 unit tests
```

## License

MIT. See [LICENSE](LICENSE).
