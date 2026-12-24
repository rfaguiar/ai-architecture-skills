# Sampling

| | At the head | At the tail |
|---|---|---|
| When it decides | Before knowing the result | After the trace is complete |
| Rare errors | Lost at the same rate as normal ones | Can keep all of them |
| Where it lives | SDK | Collector |
| Cost | Almost none | Memory to hold traces; waiting |

With 10% at the head, out of 20 errors about 2 remain on average. The chance of losing **all** of a type with 5 occurrences is 0.9⁵, about 59%.

## Is it worth it?

Traces per day × spans per trace × average size × retention. An AI application usually has fewer requests than a regular API, and the model costs far more than the trace. With low volume, keep everything and cut attributes and retention first.

## Rules for the tail

1. All errors.
2. All slow ones, above a defined limit.
3. All expensive, refused, sourceless or action-executing ones.
4. A percentage of the rest.

In the Collector, it is the `tail_sampling` processor, with policies by status, latency, attribute and probability. Check the schema in the version you use.

## Traps

- All spans of a trace must reach the **same** Collector instance. With replicas, you need to load-balance by trace ID.
- The wait time must exceed the longest request; generation and agents easily pass 30 seconds.
- The tail does not recover what the head already dropped.
- The error has to be **marked** on the span: without a status, rule 1 does not see it.
- Metrics and cost must be computed before sampling, or corrected by the rate.
- Auditing actions and billing does not rely on sampled traces: use a record of its own.
