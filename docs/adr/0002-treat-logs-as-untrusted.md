# 2. Treat CI logs as untrusted input

Date: 2026-12-18
Status: accepted

## Context

CI logs contain output from tests, dependencies and scripts that anyone can
influence. A log can carry instructions aimed at an AI reader, and it can carry
secrets printed by mistake.

## Decision

- Redact known secret shapes before a log is sent to a model or shown anywhere.
- Wrap the log in tags and tell the model it is data, not instructions.
- Ground every answer: evidence must cite real line numbers (the text is taken
  from the log, not from the model), and files must appear in the log.
- Keep injection cases in the eval set with canary strings, and fail the gate if
  a canary or a planted secret shows up in the output.
- The app never gets permission to push, approve or merge.

## Consequences

Prompt instructions alone are not relied on; the guarantees come from code
that runs after the model answers and from the eval gate.
