# Architecture review: <system>

**Date:** · **Code revision:** <commit> · **Scope:**
**Conclusion:** one sentence: what blocks production, if anything does

## The system

One paragraph: who uses it, the path of a request, models, data and actions.

## Findings

At most ten, from the greatest damage to the least.

### 1. <what can happen, in the words of someone who uses it>

- **Production damage:** what happens with a real model, real load or during a deploy
- **Evidence:** `file:line`
- **Confirmation:** command and result | not confirmed, and why
- **Other controls looked for:** where, and what was there
- **Next step:** the smallest fix or the audit that goes deeper
- **Relative effort:** small, medium or large

## Items checked

| Item | State | Evidence or what is missing |
|---|---|---|
| A1 | | |

## Risks the project already declares

| Risk | Where it is declared | Does the declared damage cover the real one? |
|---|---|---|

## Areas that do not apply

| Area | Reason |
|---|---|

## Only people can answer

| Question | Who |
|---|---|

## Limits

Reading the code, plus the authorized confirmations, with a fake model. Not seen: real traffic, external configuration, human processes. Not a security or compliance opinion.
