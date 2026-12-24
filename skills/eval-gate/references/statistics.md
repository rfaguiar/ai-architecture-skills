# What the sample lets you say

## Deterministic evaluation

If the same version always gives the same result (fake model, rule-based metric, no model judge), there is no chance to separate out: every case that changed is a real change, caused by the version. Do not compute p or write "cannot be told apart from chance"; say which cases changed and why. Confirm determinism by running the same version twice: zero cases flipping.

What follows applies when there is a real model, a model judge or another source of variation.

## Evaluation with variation

Compare the **same cases** in both versions and look only at the ones that changed. The ones that stayed the same say nothing about the difference.

| Lost × gained | two-sided p | Reading |
|---|---|---|
| 1 × 0 | 1.00 | Nothing to conclude |
| 3 × 3 | 1.00 | Cases swapped: see which |
| 5 × 0 | 0.06 | A signal, not yet conclusive |
| 6 × 0 | 0.03 | First difference below 0.05 |
| 7 × 1 | 0.07 | Not conclusive |
| 8 × 1 | 0.04 | Conclusive |

- **"Cannot be told apart from chance" is not "it is the same".** With few cases, a real regression goes unnoticed. State the size of the set.
- **One loss can be enough to block.** If the lost case is a prohibition or an important customer, the decision follows the case, not the p.
- **One run mixes version and luck.** The model varies between executions. Run the same version at least three times and see how many cases flip on their own: that is the noise. A difference the size of the noise is not a result.
- **Several metrics** raise the chance of one looking significant. Choose the deciding one beforehand.
- **Small tags** (fewer than ten cases) help you find where to look, not to conclude.
- **Do not add cases until p drops.** Set the size beforehand.
