# Execution flow

| Question | Synchronous | Streaming | Job |
|---|---|---|---|
| How long does it take? | A few seconds | Seconds to about a minute | Minutes, or unknown |
| Is a partial result useful? | No | Yes, text to read | Only the progress |
| If the client leaves? | Lost, redo it | Lost, or it must be stored | Keeps running |
| Who consumes it? | A screen or another system | A person reading | Anyone, later |
| Error midway | HTTP status | Error event **after** the 200 | "Failed" state, with a reason |
| Extra cost | None | Proxy, partial output, cancellation | Queue, state, retries, polling |

Times are orders of magnitude. Measure p95 with the real model; the limit usually comes from the proxy or the load balancer.

## Rules

- **Structured output consumed by code:** synchronous or job. Half a JSON is useless.
- **Validation that can reject the answer:** do not stream before validating. If you stream, the screen must be able to retract the text.
- **Action with side effects:** job with an idempotency key, so a retry does not duplicate it.
- **Batch with no rush:** job, using the provider's batch API if there is one.
- **Multi-step agent:** job, with progress and cancellation.

## Streaming, what to decide

How the client knows it finished; what shows if it drops; whether the partial output is stored; whether closing the screen cancels the call; whether any proxy buffers the chunks.

## Job, what to decide

States and who can read each job; retries and what to do with what always fails; the deadline after which "processing" becomes "failed"; how to notify completion; how long to keep it.

## Degraded mode

For any flow: what does the user see with the AI down? The non-AI baseline is usually the best answer.
