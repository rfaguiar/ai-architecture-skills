# Capture each stage

Prefer the debug mode or the traces the project already has. Otherwise, write a temporary script that calls the **project's own functions**: a reimplementation of the pipeline tests something else. Do not store chunk text; IDs, positions, scores and filters are enough.

## What to capture

| Stage | Fields |
|---|---|
| Planner | Normalized question, filters, exact terms |
| Retrieval | Text that was embedded, filters actually applied, IDs and scores in the order returned |
| Fusion and rerank | IDs and scores, before and after |
| Context | IDs in the order sent, total tokens |
| Generation | Model, prompt version, cited IDs |

The filter actually applied shows up in the query that reaches the database, which may differ from what the planner asked for.

## Postgres with pgvector

Export the index, without the vectors (adjust the names):

```sql
SELECT json_build_object('id', id, 'file', metadata->>'source_file',
                         'hash', metadata->>'document_hash', 'metadata', metadata)
FROM chunks;
```

With `psql -At -c "..." > index.jsonl`. Use a read-only user.

Operators: `<=>` is cosine distance, `<->` is Euclidean distance and `<#>` is the **negative** inner product. For all three, lower is better and the order is ascending. Cosine similarity = `1 - distance`.

Exact search, to separate an approximate-index error: `BEGIN; SET LOCAL enable_indexscan = off; SELECT ...; ROLLBACK;`

## LangChain

`vectorstore.similarity_search_with_score(text, k=…, filter=…)` returns document and score pairs; the direction depends on the vector store. `similarity_search_with_relevance_scores` tries to normalize to 0–1, higher is better. Check with the control chunks.

## Managed services

Ask for the response with chunks and scores, if there is an option for it. When the service does not expose a stage, write "not observable" instead of guessing.

## Traces

Join by trace ID. Confirm the trace is for the same question, the same version, and did not come from a cache.
