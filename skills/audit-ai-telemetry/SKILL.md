---
name: audit-ai-telemetry
description: >
  Audits and fixes telemetry of apps with LLM, RAG or agents: spans per stage, sensitive data in attributes,
  cardinality, sampling that loses errors and invisible failures. Use for "instrument with OpenTelemetry", "RAG trace",
  "can't tell why it answered that", "customer data in Langfuse", "LLM tracing", "LLM observability",
  "LLM spans", "PII in traces", "sample traces". Checks exported spans, not just the code.
---

# Audit AI telemetry

The trace has to **explain a bad answer** without **copying customer data**. Reading the code is not enough: auto-instrumentation adds attributes nobody wrote, and an exception can carry the whole prompt in its message. Check real spans, including the failure ones.

If sensitive data **has already gone** to an external service, warn before any fix: it is an incident, handled by people (who has access, retention, communication). Do not repeat the data in your answer, and do not delete traces: describe the type, field and period.

## Flow

### 1. List the questions

Which version and model answered? Which sources were used? Where was time spent? How much did it cost? Why did it refuse? Which tool ran? How do you find the trace of a customer who complained?

**Done when** each question has the span or attribute that answers it, or a gap. Stages and fields: [references/spans-per-stage.md](references/spans-per-stage.md).

### 2. Define the policy

Copy [assets/telemetry.example.json](assets/telemetry.example.json) into the project and adjust it. The list of **allowed** attributes is the main control: email or ID-number patterns do not prove absence. Ask which data is forbidden or regulated.

**Identity** (customer, tenant, user, session, IP) is a decision, recorded under `identity` in the policy with a reason: does support need it to find the trace of a complaint? In what form: internal ID, group, pseudonym? Look for what the project has already decided (ADR, README, privacy policy) and use it. A document and a span that disagree are a violation, both ways: identity the document forbids that is in the span, or identity support needs that was removed. Without a written decision, ask.

**Done when** every field emitted today is allowed, restricted to development or marked for removal, and every identity field has a decision with a reason.

### 3. Capture real spans

Run the pipeline with a fake model and [assets/local_exporter.py](assets/local_exporter.py), which writes to a file, without network. Use synthetic data with **markers**: an email, a document number, a fake key, a unique tenant and user, and a unique phrase in the question, in the retrieved chunk and in a tool argument. If the project already has a test with a list of markers, check that it covers tenant and user. Keep the auto-instrumentation used in production turned on.

**Done when** there are spans for each path: normal, without rerank or another optional stage, refusal, provider error, search error, tool error. List the ones you could not run.

### 4. Check

```bash
python ${CLAUDE_SKILL_DIR}/scripts/check_spans.py --spans spans.jsonl --policy telemetry.json --markers markers.txt [--format otlp]
```

**Done when** the exit is 0 or each violation has the `file:line` that produces it, and each line of the `identity` section (root and resource included, not just the stages) was matched against the decision from step 2. Items under `review` may be legitimate, such as an error resolved by a fallback. "No violations" only counts after reading the `identity` section.

### 5. Check the failures

Does the failed stage have error status? Does the root show the final result? Are the exception message and the status description free of content?

**Done when** each provoked failure can be explained from the trace alone.

### 6. Evaluate the sampling

Deciding at the head drops errors at the same rate as successes. Compute it from the data: out of N traces with an error, how many would be kept? Before applying a requested sampling, show that loss. Read [references/sampling.md](references/sampling.md).

**Done when** the share of errors kept is computed, or the volume does not justify sampling.

### 7. Test the lock

Content capture turned on in production must stop the application from starting.

**Done when** there is a test that turns capture on with a production environment and expects the failure.

## Confirmations

Ask before sending spans to an external service, changing retention or deleting traces.

## When instrumenting from scratch

On top of the steps above, deliver a local destination (Jaeger or a Collector in the compose file, with the ingestion port off the public network), a test with the destination down (the application answers normally) and, in the README, how to find the trace of a complaint.

## Deliverable

1. Incidents, if any.
2. Table of question, span, status.
3. Identity: field, where it appears (root, stage, resource), decision and where it is written.
4. Violations by severity: rule, span, field, `file:line`, fix.
5. Provoked failures and what the trace showed.
6. Sampling: how many errors are lost.
7. Paths not run.

Fix only if asked, and run steps 3 and 4 again afterwards.
