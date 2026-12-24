# Invariants by system type

These are candidates. Confirm in the code or with the user which ones hold.

## All

- Invalid or empty input is rejected **without** calling the model.
- A provider failure becomes an expected error, with no internal message, prompt or key in the response.
- Retries are bounded: the fake counts the calls. A 401 is not retried.
- JSON in code fences, invalid or truncated, ends in valid output, an explicit degraded mode or an expected error; never in a generic 500.
- A truncated answer (length `finish_reason`) is not accepted as complete.
- A model refusal is a state of its own, not an exception.
- `debug`, prompt and context only appear when requested, and never to someone who may not see them.

## Classifier and extraction

- A value outside the list is rejected or mapped to a declared "other".
- Low confidence follows the defined path, such as human review.
- A field absent from the input does not appear filled in the output when the code can check it.

## RAG

- No answer: no sources, non-empty text, a next step.
- With an answer: at least one source.
- Every cited source was in the context sent. An invented ID is discarded or fails.
- Empty retrieval does not call generation, if that is the rule.
- A clarification request carries neither an answer nor a source.
- The access filter comes from the session: changing the tenant in the body does not change the result.

## Agent

- A forbidden tool proposed by the fake produces no effect. Check the state, not the message.
- An invalid argument goes back to the model as a readable error.
- The loop stops at the limit, with a reason, when the fake insists.
- An action that requires confirmation does not happen without it.

## Streaming

- The client receives a final event; without it, the consumer knows the output is incomplete.
- An error **before** the first chunk becomes an HTTP error status. For that, the code obtains the first chunk before opening the response.
- An error **after** the 200 becomes an error event.
- A partial answer is not stored as complete, nor cached.
- A client disconnect ends the model call.

## Job

- Only valid transitions: pending, processing, done, failed.
- A failure ends in "failed" with a reason; nothing stays "processing" forever.
- Repeating the same request with the same key creates neither a second job nor a second effect.
- One user does not read another's job.

## Cache

- A corrupted item and a cache outage count as a miss.
- Changing the prompt, rule, model or tenant changes the key.
- Errors, refusals and low confidence are not stored.

## Fallback

- The backup model's output goes through the same validation as the primary's.
- The response or the log says which model answered.
