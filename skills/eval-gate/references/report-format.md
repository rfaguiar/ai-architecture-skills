# Report format

**Dataset:** JSONL, one case per line, unique `id`. `tags` is optional.

**Report:**

```json
{
  "version": 1,
  "dataset_hash": "sha256 of the dataset, with LF line endings",
  "commit": "a1b2c3d4",
  "deterministic": true,
  "created_at": "2026-12-01T10:00:00Z",
  "cases": [
    {"id": "sla-01", "tags": ["sla"], "metrics": {
      "correct_source": {"value": 1, "applicable": true},
      "correct_refusal": {"value": null, "applicable": false}
    }}
  ]
}
```

| Situation | How to record |
|---|---|
| Passed or failed | `value` 1 or 0 |
| Continuous score | 0 to 1. Convert 1–5 scales with `(n − 1) / 4` |
| Does not apply to the case | `value: null, applicable: false` |
| The evaluator failed, no score | `value: null, applicable: true`. Never 0 |
| The evaluated system did not answer (exception, timeout) | `"error": true` on the case, next to `metrics`; the gate fails |
| Lower is better | Invert: `1 − x`, and rename the metric |

`dataset_hash` is printed by `validate_run.py`. Record it **when generating** the run; filling it in later voids the check.

## Adapting another source

Write a small converter in the project, one per source. Check the field names in a real exported file: they change between versions.

| Source | Where to look | Watch out |
|---|---|---|
| Langfuse | Dataset run items and each trace's scores | Use the dataset item ID, not the trace's |
| Ragas | Per-sample table of the result | `NaN` is a measurement failure, not 0. Carry your own ID along |
| promptfoo | Per-test result in the output JSON | A test with several providers becomes one report per provider |
| Aggregates only | — | The gate cannot check coverage. Ask for the per-case export |

Drop questions and answers when converting: the gate only needs IDs and scores.
