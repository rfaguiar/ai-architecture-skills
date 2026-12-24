# Cache identity

## What goes into the key

| Item | Failure if left out |
|---|---|
| Normalized input | — |
| Prompt text (hash of the assembled prompt template, without the input) | Prompt changed and the old answer keeps coming |
| Rules and examples used when assembling | A new priority does not show up |
| Physical model and parameters | The cheap model's answer served as the strong one's |
| Output schema | A new consumer receives the old format |
| Context (chunk IDs and versions) | Document updated, stale answer |
| Tenant and permissions | **One customer's data shown to another** |
| Requested language and format | Answer in another language |
| Operation | Two routes with the same question collide |

Tenant and permissions come from the authenticated session, never from the request body.

When the fallback can answer, record in the entry which model answered and decide whether it is valid for the primary model.

## How to build it

```python
import hashlib
import json

def cache_key(operation: str, **parts) -> str:
    # default=str would hide an object whose text changes on every run: better to fail.
    body = json.dumps(parts, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return f"llm:{operation}:{hashlib.sha256(body.encode()).hexdigest()}"
```

Serialize with field names. Concatenating strings with a separator makes `("a|b", "c")` collide with `("a", "b|c")`.

In a semantic cache, the key becomes a **mandatory filter** before the similarity search: same tenant, operation and version; only then does similarity decide. Filtering after the k nearest neighbors can hide a valid item and, if forgotten, leaks data.

## Tests

| Test | Expected |
|---|---|
| First time | Miss, one model call |
| Repeat | Hit, no new call |
| Different whitespace or case | Hit, if normalization covers it |
| New prompt, rule, model or schema | Miss |
| Back to the old version | Hit on the old item |
| Another tenant, same question | Miss |
| Corrupted item; cache down | Miss, correct answer |
| Invalid answer, refusal, low confidence | Not stored |
| Many identical requests at once | One model call, if there is a lock; otherwise, state the cost |
