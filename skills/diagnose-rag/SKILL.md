---
name: diagnose-rag
description: >
  Diagnoses a wrong, incomplete or outdated RAG answer: finds the stage that caused it (index, planner, filter,
  retrieval, rerank, context, generation) with a one-variable experiment. Use for "the RAG answered wrong",
  "it can't find the document", "it's using an old version", "retrieval returns irrelevant chunks",
  "I raised top-k and it didn't help", "RAG debugging", "wrong chunks retrieved", "stale index".
  Starts from concrete failing cases; does not build a metrics suite.
---

# Diagnose a RAG

Find the stage that **caused** the error before changing anything. The prompt is the most visible file and rarely the cause: if the context arrived wrong, no prompt fixes it.

Two principles:

- **A symptom is not a cause.** The reranker drops the chunk because retrieval never handed it over; retrieval missed it because the filter excluded it; the filter came from the planner.
- **One variable at a time.** A confirmed cause is one that, changed alone, brings the right chunk back.

Scripts live in `${CLAUDE_SKILL_DIR}/scripts` (or in this file's folder). Python 3.11+, no dependencies, read-only.

## Flow

### 1. Pin down the case

Write down the question, the answer received, the expected answer and the document that supports it. If the expected answer is missing, ask: "which document should answer this?". Without a concrete case, ask for one and stop. Reproduce the error.

**Done when** all four are written and the error was reproduced, or the failure to reproduce is stated.

### 2. Check the source and the index

Is the fact in the source? Is it whole within a single chunk, with the context that gives it meaning? Does the index hold the current version? Export the index, without the vectors, and run:

```bash
python scripts/check_index.py --sources <folder> --index index.jsonl [--manifest m.json] --pattern "*.md"
```

The list of metadata values shows whether a filter uses a value that does not exist. How to export: [references/capture.md](references/capture.md).

**Done when** each question has a yes or no, with evidence.

### 3. Determine the score direction

Distance: lower is better. Similarity: higher is better. Function names mislead: in LangChain, `similarity_search_with_score` returns a distance on several vector stores. Check the documentation **and** measure two control chunks, one correct and one absurd.

**Done when** the direction that applies is written down, with both numbers.

### 4. Walk the stages

Record the position of the right chunk after filter, retrieval, fusion, rerank and context assembly:

```bash
python scripts/stage_positions.py capture.json
```

**Done when** the first stage where it disappears is identified. If it reaches the context, the cause is in generation: conflicting chunks, position, instruction or model.

### 5. State the cause

Look at the **input** of the stage where it disappeared, starting with the filters. Use the table in [references/symptoms.md](references/symptoms.md).

**Done when** there is a hypothesis that explains the loss and an experiment that would refute it.

### 6. Confirm

Repeat only that stage, changing only one thing: without the filter, with another value, with the order reversed.

**Done when** the chunk reappears, or the hypothesis fell and you went back to step 5.

### 7. Propose the smallest fix

Write a test that fails today and would pass afterwards. Warn that the change may make other questions worse and must be run against the whole set.

**Done when** the fix and the test are described. Apply it only if the request includes fixing.

## Misleading shortcuts

| Temptation | Why it fails |
|---|---|
| Raise top-k | The filter acts first. If it fails with k = 8 and with k = 50, the chunk was excluded or is not in the index |
| Switch the embedding model | Requires reindexing everything and is rarely the cause |
| Tell the prompt "be precise" | Does not create missing information |
| Reindex everything | Destroys the evidence. Export first |

## Confirmations

Ask before reindexing, deleting chunks, writing to the index or making more than ten paid calls. Captures may contain customer data: store them outside the repository and say where they are at the end.

## Report

```markdown
**Cause:** stage and reason, in one sentence
**Symptom:** where the chunk disappeared
**Proof:** what changed in the experiment, with positions before and after
**Smallest fix:** `file:line`
**Test:** question and expected chunk
**Not verified:**
```

To measure the whole set, use `llm-evaluation` or `evaluate-rag`, if installed. A document planted on purpose is a case for `red-team-ai-app`.
