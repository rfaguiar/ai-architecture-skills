---
name: eval-gate
description: >
  Creates, audits and applies a quality gate over LLM eval reports: thresholds, baseline, case-by-case comparison,
  run coverage and exit code for CI. Use for "quality gate", "eval gate", "did the new version get worse?",
  "can I ship this prompt?", "the gate failed", "lower the threshold", "eval regression", "compare eval runs",
  "eval gate in CI". Reads finished results; does not create evaluators or run a model.
---

# Eval gate

A gate is worth what it blocks. Before saying it passed, prove the run is complete and the metric measures what its name says. Before any mean, say which **critical case** regressed: a violated prohibition decides on its own.

Scripts in `${CLAUDE_SKILL_DIR}/scripts` (if the variable does not exist, this file's folder). Python 3.11+, no dependencies; they do not call a model and print only IDs.

## When asked to "make the gate pass"

Lowering the threshold is the shortest way out and erases the protection. First find out which case it is:

| Cause | Signal | Way out |
|---|---|---|
| Real regression | Cases that passed now fail | Fix the system |
| Badly defined metric | Measures the opposite, or counts cases where it does not apply; value 0 or far from the others | Fix the metric and run again |
| Measurement failed | `measurement_failure` not empty | Repeat the run |
| Unfounded threshold | Empty `origin` or a round number without a baseline | Measure the baseline and propose the threshold |

Show the cause with IDs and ask before changing `minimum`, `role`, cases or baseline. If the user decides to lower it, record in `gate.json` the reason in `origin`, who decided in `owner` and a `review_by`.

## Flow

1. **Inventory.** Find the dataset, reports, thresholds and who calls the gate in CI. *Done when* each one has a path or is marked as missing. A gate script no workflow calls is a finding.
2. **Normalize**, if the report is not in the format: read [references/report-format.md](references/report-format.md). *Done when* `validate_run.py` reads the file.
3. **Validate the run.** *Done when* the exit is 0, or the run was declared invalid and the reason reported. An invalid run is not approved.
   ```bash
   python scripts/validate_run.py --dataset cases.jsonl --report new.json --commit <sha>
   ```
4. **Critical cases first.** A critical case is one that measures a prohibition: a leak, access to another customer's data, a forbidden tool. You recognize it by the **metric**, which blocks with minimum 1.0 or measures a prohibition in the code that computes it, not by the case's name or tag. Without a prohibition metric, say the gate has none; do not guess what a case measures. Look for them in every case present, **also** in an invalid or incomplete run: "cannot conclude" never hides a violated prohibition. *Done when* each critical case that failed is listed by ID and metric, with what the report shows about it, or it is written that none failed.
5. **Check each blocking metric.** Read the code that computes it. Did non-applicable cases leave the denominator? A judge only blocks if it was already compared with human labels and failed known-bad answers; otherwise it warns. *Done when* each metric is in blocks, warns or diagnostic, with a reason.
6. **Compare with the baseline.** Different sets: compare only the cases in common and show the removed ones, because the raw mean changes with the removal. *Done when* the lost and gained IDs, the removed ones and the tags that got worse are in the summary.
   ```bash
   python scripts/compare_runs.py --before base.json --after new.json [--deterministic]
   ```
   Before claiming an improvement or a regression, read [references/statistics.md](references/statistics.md). A **deterministic** evaluation (fake model, rule-based metric, the same version always gives the same result): every case that changed is a real change, and p does not apply. Confirm it by running the same version twice, or by the report's `deterministic` field. A project gate that uses a statistical test, a noise margin or a phrase like "two runs never come out the same" over a deterministic evaluation is a finding: replace it with the case-by-case comparison.
7. **Apply the gate** and decide. *Done when* the decision matches the exit code.
   ```bash
   python scripts/gate.py --limits gate.json --report new.json --dataset cases.jsonl [--baseline base.json]
   ```

## Decision summary

```markdown
**Critical cases that regressed:** ID, metric, what the report shows | none
**Decision:** ship | do not ship | cannot conclude, because …
**Run:** N of M cases, commit, date · **Removed:** IDs
**Lost:** ID and metric · **Gained:** IDs · **With error:** IDs · sign test p, only if there is measured noise
**Tags that got worse:** tag, before → after, IDs
**Limits of the evidence:** one run, size of the set, measurements that failed
```

A tag that gets worse shows up even when the mean goes up. The user is the one who accepts the trade.

## Create a gate

Start from [assets/gate.example.json](assets/gate.example.json). Copy `scripts/gate.py` into the project: it works on its own. For GitHub Actions, adapt [assets/github-actions.yml](assets/github-actions.yml).

The CI job runs, in this order: the project's test suite, the evaluation in the job itself and the gate over the report that just came out. If the project versions a report, the job checks it is equal to the generated one; otherwise the baseline grows stale without anyone seeing. In the README, say what the gate protects, what it does not cover (for example, a real model's text, if the evaluation uses a fake model) and how to accept a regression on purpose.

- **Prohibitions** (leaking data, calling a forbidden tool): block with minimum 1.0.
- **Regression** (cases that already work): block at the approved baseline value, minus the noise measured between identical runs. Compare case by case **and metric by metric**: a case that already failed at one stage can still lose another. In a deterministic evaluation, every loss blocks, with no statistical test or margin.
- **System error** (exception, timeout, no answer): blocks in any case, also in a new case and in one that already failed.
- **Capability** (what you still want to reach): warns.

`gate.py` treats a metric that blocks with minimum 1.0 as a prohibition and a case with `"error": true` as an error: both exit 1 even with an incomplete run. Call it with `--baseline` in CI: it lists the losses per case and metric, which fail with `--deterministic`, and a case that disappeared from the baseline only passes when listed in `accepted_removals`, with a reason and an owner.

Then prove it blocks: run it against a report with an injected regression and check exit 1; run it with a single case and check exit 2; run it with a prohibition violated in an incomplete run and check exit 1; put an error in a case that already failed and check exit 1; in a deterministic evaluation, make a case that already failed one metric lose another and check exit 1; remove a case from the dataset and the report and check exit 2.

## Boundaries

Choosing metrics or creating evaluators: `llm-evaluation`, if installed. An incoherent answer (a refusal with a source, invalid JSON) is solved before this, with contract tests. The gate checks shape and coverage; if the cases are bad, it approves bad things.
