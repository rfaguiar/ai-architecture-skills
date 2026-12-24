---
name: calibrate-llm-cache
description: >
  Designs, audits and calibrates LLM response caching: what can be reused, a key with prompt, rules, model
  and tenant, and a semantic threshold tested against labeled pairs. Use for "semantic cache", "similarity threshold",
  "cache the AI's answer", "the cache returned the wrong answer", "LLM response cache", "cache key for prompts".
  Does not cover the provider's prompt caching.
---

# LLM response caching

An exact cache fails on **identity**: the key forgets something that changes the answer. A semantic cache also fails on **similarity**: "P1 SLA" and "P2 SLA" are nearly identical and have different answers. That is why there is no universal threshold, and "no threshold separates these pairs" is a valid and useful answer.

The provider's discount for a repeated prefix (`cached_tokens`) is a different subject, outside this skill.

If the cache has already served one customer's data to another, treat it as an incident first: suggest turning off cache reads before investigating.

## Flow

### 1. Decide whether caching fits, per operation

| Situation | Decision |
|---|---|
| Depends on live data ("how much did I use this month") | Do not cache the answer. Query the data; cache the stable part, if any |
| Performs an action | Do not cache |
| Depends on the user | Only with user and permissions in the key |
| Same input, same answer | Exact |
| Many phrasings of the same question, cheap error, generic answer | Candidate for semantic |

**Done when** every operation has a decision and the reason.

### 2. Define the identity

List everything that changes the answer and follow [references/identity.md](references/identity.md). Derive versions from content, by hash: a number maintained by hand depends on someone remembering.

**Done when** changing any item produces a new key, with a test, including a test with two tenants.

### 3. Start with exact

Measure real repetition: repeated requests ÷ requests, per operation. Normalize only whitespace and case, if that does not change the meaning.

**Done when** there is a repetition rate, or the missing data is stated. If exact is enough, stop here.

### 4. Build the pairs

Only if semantic makes sense. Half should be reusable and half not, including the hard cases from [references/hard-pairs.md](references/hard-pairs.md). Propose pairs; **a domain expert labels them**, because the label is the business rule. Anonymize the ones that come from production.

**Done when** there are 30 or more labeled pairs, or the result carries the mark "preliminary".

### 5. Calibrate

Ask how much wrongful reuse is acceptable for this operation. Then:

```bash
python ${CLAUDE_SKILL_DIR}/scripts/calibrate.py pairs.jsonl --max-error 0 [--order lower_better]
```

Use `lower_better` if the score is a distance. The script needs the similarities already computed, with the **same** embedding model the cache uses.

- `threshold`: report the value, the holdout interval and the pairs that fail. Zero errors on a few pairs is not a zero rate.
- `not_separable`: do not recommend a number. Show two or more conflicting pairs and the alternatives in `hard-pairs.md`.
- `insufficient_sample`: say how many pairs are missing.

**Done when** the verdict is written with the failing pairs, the embedding model and the date.

### 6. Define what gets written

Validate before writing. Do not store errors, refusals, truncated answers or low confidence. TTL is a safety net, not invalidation: a rule change changes the key.

**Done when** every rule has a test.

### 7. Make it auditable and fault-tolerant

The response or the log says: origin (model, exact, semantic), item, similarity, threshold and version. A corrupted item or a cache outage becomes a miss.

**Done when** the corrupted-item and cache-outage tests pass.

## Confirmations

Ask before clearing an existing cache, generating paid embeddings in bulk or adopting a threshold with a known error. With untrusted users, a collision can be provoked: isolate per user or stay with exact.

## Deliverable

Decision per operation, key composition, calibration table with verdict, tests and what was not measured.
