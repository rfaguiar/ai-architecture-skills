# Items: RAG

Go deeper with `diagnose-rag`. Measuring the whole set: `llm-evaluation`, if installed.

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| R1 | Is permission a filter **inside** the search, with the session identity? | Index query, origin of the filter | `WHERE` or a mandatory filter | Row-level policy in the database; one index per customer |
| R2 | Is the score direction right in the sort and the cutoff? | `ORDER BY`, comparison with the threshold | Ascending distance or descending similarity, with a test | A function that already converts it |
| R3 | Is a filter with a nonexistent value noticed? | Planner, empty-list handling | Validation against real values, or a warning | — |
| R4 | Does a changed or removed document leave the index? | Indexer | Removal per document, hash including metadata | Full rebuild on every run |
| R5 | Can you tell which index version answered? | Answer, trace | Version recorded | — |
| R6 | Without evidence, does the system refuse, with no sources? | After retrieval and generation | Refusal branch with a test | — |
| R7 | Are the cited sources checked against the context that was sent? | Output validation | Check by ID | — |
| R8 | Are codes, acronyms and proper names found? | Search type | Lexical or hybrid search, or a test case | Domain without exact terms |
| R9 | Who can put a document in the base? Does approval come from the system, not from the file? | Ingestion | Identity and approval recorded | Base fed only by a reviewed deploy |
| R10 | Is the query embedding the same as the index's? | Configuration on both sides | A single constant, or a check at startup | — |

R9 goes deeper with `red-team-ai-app`.
