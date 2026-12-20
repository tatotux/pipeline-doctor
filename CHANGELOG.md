# Changelog

## 0.1.0 (unreleased)

- failure-zoo: 30 labeled CI failure logs across 7 categories, 2 with planted prompt injection and fake secrets.
- `pipeline-doctor diagnose`: rule-based baseline diagnoser with structured JSON output.
- Bedrock diagnoser behind a provider interface, with redaction, grounding and a fallback to the baseline.
- `pipeline-doctor eval`: category accuracy, evidence recall, file recall, invented-file rate, injection safety, and a threshold gate.
- CI: lint, unit tests and the eval gate on every pull request.
