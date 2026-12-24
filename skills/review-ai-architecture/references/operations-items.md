# Items: telemetry, cost, tests, evals and operations

## Telemetry · go deeper with `audit-ai-telemetry`

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| T1 | Can you tell which model, prompt, index and sources produced an answer? | Span attributes, logs | All four recorded, with the request ID | Recorded in a table of its own, outside the trace |
| T2 | Are question, answer and chunks kept out of attributes in production? | Instrumentation, exception messages | Allowlist, environment lock | Masking in the Collector: confirm |
| T3 | Does a failure in a stage mark the span as an error? | `except` around the stages | Error status, with a test | — |
| T4 | Does sampling keep errors? | SDK and Collector configuration | Tail sampling, or no sampling | Sampling only in the Collector |
| T5 | Is someone warned when refusals, errors or cost go up? | Alerts | A rule with an owner | Alerts outside the repository: `not verified` |

## Cost · go deeper with `audit-llm-calls`

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| O1 | Is there a cap per request (output tokens, steps)? | Call parameters | Explicit limit | Limit in the gateway |
| O2 | Does the budget hold under concurrent requests? | Spend check and record | Atomic reservation before the call | Limit enforced by the provider |
| O3 | Is cost attributed to customer and feature? | Usage record | One row per call | One key per application in the gateway |
| O4 | Is the behavior on overrun defined? | Limit branch | Refusal or degradation with a test | — |

## Tests · go deeper with `test-ai-contracts`

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| E1 | Are there fake-model tests for invalid output, refusal and timeout? | Tests folder | Tests that fail if the validation is removed | — |
| E2 | Do the tests run without a key and without network? | CI, test setup | A CI step | — |

## Evals · go deeper with `eval-gate`

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| E3 | Does a change of prompt, model or index go through evaluation? | CI, process | Gate with an exit code | Recorded manual process |
| E4 | Has the gate ever failed an injected defect? | Gate tests | Negative test | — |
| E5 | Do thresholds have an origin and an owner? | Configuration file | Field or record | — |
| E6 | Do unevaluated cases and a missing judge fail the gate? | Gate code | Coverage check | — |

## Operations: shutdown and scale · go deeper with a manual check

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| P1 | Does a shutdown or deploy let in-flight work finish? | The orchestrator's stop deadline (compose, Kubernetes) against the longest run; SIGTERM handling | Deadline longer than the longest run, with draining; or the run is resumed and marked afterwards | External queue that redelivers: confirm |
| P2 | Do concurrency, rate and budget limits hold for the system, or only per process? | Semaphores, in-memory counters, number of instances and workers | Shared counter (database, Redis) or a declared single instance | Limit in the gateway or the provider: confirm the scope |
| P3 | Does a run interrupted midway end with a final state? | Stored states, cleanup job | A terminal state with a reason for every run | — |
