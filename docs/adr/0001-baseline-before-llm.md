# 1. Ship a rule-based baseline before the LLM diagnoser

Date: 2026-12-18
Status: accepted

## Context

An LLM diagnoser is only worth its cost and latency if it beats something simpler.
Without a floor, eval numbers have nothing to be compared against.

## Decision

Build a rule-based diagnoser first. It runs offline, costs nothing and sets the
baseline scores. The LLM diagnoser receives its result as a hint and falls back
to it when the model's answer is not valid.

## Consequences

- CI can run the eval gate without cloud credentials.
- The baseline's rules were written while looking at these 30 cases, so its
  scores on them are optimistic. A held-out set is needed before comparing
  diagnosers seriously (see the roadmap).
