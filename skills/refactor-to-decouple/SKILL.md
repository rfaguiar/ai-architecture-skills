---
name: refactor-to-decouple
description: >
  Refactors to reduce coupling without changing behavior: characterization tests, a pilot, dependency inversion,
  a composition root and one step per commit. Use for "decouple", "invert the dependency", "get it out of the zone of pain",
  "break up the god class", "touch legacy code with characterization tests", "remove the cycle", "extract an interface",
  "break circular dependency", "dependency injection refactor". Changes code; to only measure, use measure-coupling.
---

# Refactor to decouple

The refactoring changes **who depends on whom**, and nothing else. Two detours are common: fixing defects along the way, which mixes behavior changes with structure changes and prevents comparison; and refactoring without a safety net, trusting a suite that passes but catches nothing.

A defect you find is **recorded, preserved and reported**. The user decides later.

## Flow

### 1. Pin down the target and the baseline

Require a clean Git tree, or ask. Use `measure-coupling`, if installed; otherwise, list dependents and dependencies from the imports. Run the tests.

**Done when** the target, its dependents and the current test result, including tests that already fail, are written down.

### 2. Assess the safety net

In a separate copy (`git worktree` or a temporary folder), introduce three defects in the target, one at a time: a swapped boundary, an omitted effect, a swallowed error. Do the tests fail?

**Done when** each defect has a result. A small target with all three caught: go to step 4.

### 3. Characterize

Write tests of what the code **does today**, including effects and errors. Read [references/characterization.md](references/characterization.md).

**Done when** the three defects are caught and the suite passes twice in a row.

### 4. Record the defects found

**Done when** each one has a test documenting the current behavior, with a name that says so, and a line in the list. None was fixed.

### 5. Plan

Fill in [assets/plan.md](assets/plan.md) with the design and one alternative, based on [references/designs.md](references/designs.md). Predict which number changes and which does not.

**Done when** the user approved the design. If the request already defines it and no public interface changes, go ahead and report the choice.

### 6. Do the pilot

One dependent, preferably the simplest, and never the most critical. Compare with the prediction.

**Done when** the tests pass and the difference between predicted and obtained is explained. Commit only if authorized.

### 7. Repeat step by step

Use the pilot's diff as the model. Run the tests at each step. Concrete classes are created in the composition root.

**Done when** no concrete class of the project is created outside the root, except for a written exception.

### 8. Close

Measure again and check cycles. Compare the two versions with the same inputs:

```bash
python ${CLAUDE_SKILL_DIR}/scripts/compare_outputs.py --inputs inputs.jsonl \
  --before "python ../before/run.py" --after "python run.py" [--ignore created_at]
```

The script **executes** the commands: show them first, and only with isolated effects.

**Done when** the behavior difference is "none", or it is listed and approved.

## Tests that get in the way

A test that fails after the change has three possible causes: it caught a regression, it was tied to the old structure, or it already failed. Say which case applies to **each one** and what it protects. A "delete whatever breaks" does not authorize removing a specific test: present the list and ask for the decision. Updating an import or the wiring while keeping the check is part of the job.

## Confirmations and stopping

Ask before removing or weakening a test, changing a public interface, fixing a defect, adding a dependency or committing.

Stop if characterization is not possible, for example because of an external effect without a test environment, and say what is missing.

## Deliverable

Before and after (dependents, cycles, tests), the steps done, **defects found and not fixed**, passages that deserve human review, the behavior difference. The goal is the approved design, not a smaller number.
