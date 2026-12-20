# 3. Keep a held-out set the rules are never tuned on

Date: 2026-12-20
Status: accepted

## Context

The baseline rules were written while reading the 30 dev cases, and score
100% on them. That number says nothing about logs the rules have not seen.

## Decision

Add `failure-zoo/holdout/`: 14 cases from other tools and languages (RSpec,
Vitest, Cypress, Poetry, Yarn, flake8, golangci-lint, Cargo, the legacy Docker
builder, Terraform apply, Kubernetes, OIDC), written after the rules. The rules
and the retrieval are not changed to fit these cases. Held-out cases have no
`fix.json`, so they are never part of the fix memory, and each one lists the
dev cases whose fix applies (`similar_to`) to score retrieval.

The gate checks each set against its own thresholds. Held-out thresholds sit
just under the current baseline, so they catch regressions; they are not a
target.

## Consequences

- The honest baseline number is 43% category accuracy on unseen logs. That is
  the bar the LLM diagnoser has to clear.
- One fix was made after reading held-out results: Go test output quoted a
  prompt-injection line as evidence. The fix (an injection filter in the guard)
  is a security change, not a classifier change, but the held-out injection
  metric is no longer an independent test of it. The next batch of held-out
  cases should include new injection styles.
- Once a held-out case is used to tune anything, it moves to the dev set and
  is replaced.
