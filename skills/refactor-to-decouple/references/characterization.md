# Characterization tests

They record what the code does, right or wrong. Run it, look at the result and pin it. If it looks wrong, note it; do not fix it.

## Choosing inputs

- One normal case per code path.
- Boundaries: zero, empty, one, exactly at the limit, one above, a repeated item, a negative value.
- Each error: type, message visible to the caller and **state after the error**. Did it write half?
- Order and repetition: call it twice.

Repeated items and state after an error are the ones that hide the most defects.

## Isolating

| Source of variation | How to pin it |
|---|---|
| Clock | Inject or replace the time function |
| Random, UUID | Fixed seed or fake generator |
| Database | Temporary file or schema, created and seeded in each test |
| Network | Local server or a fake at the transport |
| Set ordering, or a query without `ORDER BY` | Sort in the test, and note it |
| Environment, time zone, locale | Pin it in the test |

If the target cannot be isolated, cut from the outside: test through the route or the command. The test gets slower and survives the refactoring better.

## Recording effects

The return value tells half the story. Also record rows written, messages sent and the arguments of external calls, in order.

## Pin behavior, not structure

A test that checks "called `repo.save` with these arguments" breaks in the refactoring without any regression. Prefer the final effect: the row is in the database.

Tests that instantiate the target directly will change along with it. Put the wiring in one function, so only one place changes.

## Naming preserved defects

```python
def test_current_repeated_line_exceeds_stock(self):
    # Current behavior, probably a defect. See "Recorded defects" in the plan.
```

## Proving the net

Introduce defects in a separate copy. If no test fails, the suite is decorative. Line coverage does not replace this: a line executed without a check counts as covered.
