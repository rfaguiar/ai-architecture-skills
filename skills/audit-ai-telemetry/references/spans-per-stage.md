# What to record per stage

Record decisions, counts, versions and internal IDs. Content stays out.

| Stage | Record | Answers |
|---|---|---|
| Root (request) | Feature, app version, result (answered, refused, degraded, failed), reason, customer group | What happened? |
| Planner | Names of the filtered fields, question type, rules version | Did the filter exclude the document? |
| Cache | Source (miss, exact, semantic), similarity, threshold, version | Did this come from the cache? |
| Search | Index version, k, total returned, chunk IDs | Did it find the document? |
| Rerank | In, out, minimum score | Did the rerank drop it? |
| Generation | Model requested and the one that answered, prompt version, tokens, finish reason, attempt, fallback | Who answered, and what did it cost? |
| Validation | Rules failed | Why did it refuse? |
| Tool | Name, authorized or not, reason, result | What did the agent do? |

## Watch out

- **A filter value** can be customer data; the field name is not.
- **A chunk ID** must not contain a title or a sensitive path.
- **Exceptions:** `record_exception` copies the message and the stack, and the SDK repeats the message in the status description. Record `error.type` and a fixed message. In Python, `start_as_current_span(..., record_exception=False, set_status_on_exception=False)` turns off the automatic behavior; set the status yourself.
- **A span name** has few values: `chat model`, not `chat user-123`. What varies goes in an attribute.
- **User and tenant** in a trace attribute: a step 2 decision, with a reason, in any span, the root included. In metrics they multiply series; prefer a group or a plan.
- **Baggage** travels to external services along with the headers: keep sensitive data out of it.
- **Streaming:** end the span on the last chunk, not when the function returns the generator. Record the time to the first chunk.
- **Threads, queues and jobs:** propagate the context or use a link; otherwise loose traces appear.

## Names

The OpenTelemetry GenAI conventions were still changing in 2026. Check the names in the current documentation and keep them in **one** module, so you change them in a single place. Ready-made instrumentations have their own option to capture content: check the default in the installed version.

## LLM tools (Langfuse, LangSmith and others)

They usually store input and output **by default**, because that is their job. Look for the option to mask or not send, who has access, the region and the retention. Export a few traces and check them with the same script, converted to the normalized format.
