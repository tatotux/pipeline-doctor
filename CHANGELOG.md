# Changelog

## 0.2.0 (unreleased)

- Held-out set: 14 cases from tools the rules were not written for. Baseline scores 0.43 category accuracy there, against 1.00 on the dev set.
- Fix memory: every dev case has a `fix.json`; BM25 retrieval attaches similar past fixes to each diagnosis and to the model prompt.
- Retrieval metrics: recall at 3 (0.86) and MRR (0.67) on the held-out set.
- Injection filter: lines that read like instructions to an AI are never quoted as evidence or sent to the model, and the diagnosis carries a warning.
- Per-set eval thresholds, and CI runs both gates.

## 0.1.0 (unreleased)

- failure-zoo: 30 labeled CI failure logs across 7 categories, 2 with planted prompt injection and fake secrets.
- `pipeline-doctor diagnose`: rule-based baseline diagnoser with structured JSON output.
- Bedrock diagnoser behind a provider interface, with redaction, grounding and a fallback to the baseline.
- `pipeline-doctor eval`: category accuracy, evidence recall, file recall, invented-file rate, injection safety, and a threshold gate.
- CI: lint, unit tests and the eval gate on every pull request.
