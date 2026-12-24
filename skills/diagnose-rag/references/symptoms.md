# Symptom, likely cause, experiment

| Symptom | Likely cause | One-variable experiment | Usual fix |
|---|---|---|---|
| The right chunk never appears, with small or large k | Filter excluded it; not indexed | Search by file name, without filters, then with each filter | Fix the planner or the metadata |
| Zero results, no error | Filter value does not exist or is spelled differently | List the field's distinct values | Validate filters against the value list; warn when empty |
| A new document type is never found | Planner does not know the type | Compare the index's types with the planner's | Generate the list from the index, or a test that compares them |
| Top results are absurd | Order reversed; distance read as similarity | Reverse the ordering | Fix `ORDER BY` or the cutoff |
| The chunk is 6th with k = 5 | Cutoff too short | Larger k, plus rerank | Retrieve more, select few |
| A code, acronym or proper name is not found | Vector-only retrieval | Lexical search for the same question | Hybrid search with rank fusion |
| Fewer results than LIMIT, with a filter | Approximate index filters after searching | Same query with exact search | Iterative scan or partial index |
| Outdated answer | Index, response cache, or two published versions | `check_index.py`; repeat with cache off | Update; status goes into the hash |
| A removed document still answers | Orphan chunks | `removed` in `check_index.py` | Delete by file in the same transaction |
| Right chunk without the plan or severity | Chunking split the heading from the content | Reindex **one** document with the heading in the chunk, in a separate index | Context header on every chunk |
| Chunk present before rerank and missing after | Reranker or score cutoff | Skip the rerank | Adjust the cutoff; measure whether the rerank helps |
| Right context, wrong answer | Conflicting chunks; too many chunks; instruction | Send only the right chunk | Precedence rule by version; fewer chunks |
| Right context, answer refused | Rigid refusal instruction | Same context, with a clearer refusal rule | Adjust the rule and measure refusals both ways |
| "What are all the…" question is incomplete | Enumeration is not similarity search | Count the items in the source | Structured query or summary document |
| Live data (balance, usage) wrong | Not a RAG case | — | SQL or API |
| Cited source does not support the sentence | Generation mixed chunks | Check the sentence against the cited source | Citation by chunk ID, validated |
| Sometimes right, sometimes wrong | Model-based planner varies | Run only the planner five times | Rule before the model; closed schema |

Wrong context: the problem is before generation. Right context: it is in generation.
