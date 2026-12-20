# 4. Start fix retrieval with BM25, not embeddings

Date: 2026-12-20
Status: accepted

## Context

A diagnosis is more useful when it says "this looks like a failure we fixed
before, and here is how". That needs retrieval over past failures and their
fixes. Embeddings are the usual choice, but they need a model call per query,
credentials in CI, and a vector store.

## Decision

Index each past case (category, evidence lines, fix summary) with BM25 in pure
Python, built in memory from `failure-zoo/cases`. Measure it on the held-out
set with recall at 3 and mean reciprocal rank.

## Consequences

- Retrieval runs offline in CI, and its numbers are the floor an embedding
  retriever has to beat.
- On the held-out set, BM25 puts a relevant fix in the top 3 for 12 of 14 cases
  (recall at 3 = 0.857, MRR = 0.667).
- It misses where the words differ but the meaning is the same: "The action
  has timed out" does not match "exceeded the maximum execution time". That is
  the case for trying Bedrock embeddings next, behind the same interface.
