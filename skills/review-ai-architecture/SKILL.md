---
name: review-ai-architecture
description: >
  Manual production readiness review of an app with AI: model access, cache, RAG, telemetry,
  evals, security and agents, with evidence per item and a pointer to the specific audit.
  Production readiness review for LLM, RAG and agent apps.
disable-model-invocation: true
---

# Review the architecture of an AI application

A **broad and shallow** review: it finds where to dig deeper. If the user named a folder, start there. Read first; run things only in step 5, with authorization, to confirm the severe findings. Always use a fake model and local services: a real model, external services and other audits wait until the user asks for them. Never print secrets.

## States

| State | When |
|---|---|
| `meets` | There is evidence at `file:line` |
| `fails` | There is evidence of the defect, and no other control covers it |
| `not applicable` | With a reason |
| `not verified` | Access or information is missing: say what to ask for, and from whom |
| `declared` | The defect exists, and the README or an ADR already declares it as a known limit, with a reason |

Absence of evidence never becomes `meets`. Configuration that is not in the repository, such as the gateway's, is `not verified`.

## Flow

### 1. Map

Follow one real request from start to end: input, identity, models, stores, tools, effects. Repository with several services: ask for a slice.

**Done when** every model call and every external effect has a `file:line`.

### 2. Choose the areas

| Area | Applies if | Read |
|---|---|---|
| Model access | Always | [access-and-cache-items.md](references/access-and-cache-items.md) |
| Response cache | There is a cache | the same file |
| RAG | There is context retrieval | [rag-items.md](references/rag-items.md) |
| Telemetry | Always | [operations-items.md](references/operations-items.md) |
| Cost | Always | the same file |
| Tests and evals | Always | the same file |
| Operations: shutdown and scale | Always | [operations-items.md](references/operations-items.md) |
| Agents | The model chooses tools | [agent-items.md](references/agent-items.md) |
| Security | Always | the same file |

**Done when** all nine areas are marked, with a reason for those that do not apply.

### 3. Verify

Start with irreversible damage: actions, customer data, money. Read the whole path of each effect: what the user reads after an action (a message, an explanation) is an effect too, and it has to match what the code did.

**Done when** every item of the applicable areas has a state and evidence.

### 4. Try to knock down each failure

Does the control exist in another layer: middleware, gateway, database, decorator, configuration? Each item lists its common false positive.

**Done when** each failure you keep says where you looked for another control and found none. If the layer is not visible, the state is `not verified`.

### 5. Confirm the severe ones

For each failure that can cause irreversible damage or stop the service, write the smallest command that confirms it: a specific test, the app in the local compose with a fake model, a timed shutdown, two identical calls. Show the list to the user **all at once**, with what each command does and what it touches, and run only what they authorize. Tear down what you started (containers, volumes) when done.

**Done when** each severe failure is `confirmed` (command and result), `refuted` (and leaves the findings) or `not confirmed`, with the reason: no authorization, no local environment, a command that would need a real model.

### 6. Rank and route

Rank by damage **in production**: a real model, which varies and errs; real load, with more than one instance; restarts and deploys. Do not rank by how easy the fix is. What the project already declares as a limit (`declared`) goes to the table, outside the ten findings, unless the damage is bigger than what was declared.

**Done when** each finding has production damage, evidence, confirmation, next step and relative effort.

## Deliverable

`ai-architecture-review.md`, from [assets/report.md](assets/report.md): at most ten findings; the rest goes in the table. Each one points to the skill that goes deeper, if installed, or to the manual check. Ask the user whether they want to run any.

State the limits: reading the code, plus the authorized confirmations, with a fake model; it does not see real traffic, external configuration or human processes, and it is not a security or compliance opinion.
