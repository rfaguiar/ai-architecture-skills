---
name: design-ai-feature
description: >
  Drives the architecture decision for an AI feature before any code: does it need AI?, role and autonomy,
  RAG, SQL or long context, synchronous, streaming or background job, cost of an error, and limits. Use for
  "I want to add AI to", "should we use RAG?", "a chatbot for", "agent or rule?", "streaming or queue?",
  "should we use an LLM for", "RAG vs long context", "AI feature design". Ends in a recorded decision, not in code.
---

# Design an AI feature

Decide the AI's role before the tool. Framework, model and vector database are the last choices, and sometimes not needed at all. "Don't use AI here" is a good outcome.

You do not know the organization's political, commercial and regulatory constraints: ask. At most **three questions at a time** and twelve in total; whatever is left becomes "to decide" in the brief. If the user says "I don't know", record it and move on.

## Flow

### 1. Read what exists

Answer on your own whatever the repository already tells you: data, volume, systems, permissions.

**Done when** only questions that depend on people remain.

### 2. Pin down the problem and the harm

Who uses it, what changes for that person, what happens when the answer is wrong, who is accountable for it.

**Done when** all four are written. If money, personal data, health, employment or an irreversible action is involved, ask for the limit, the owner and how to undo it **before** proposing a design.

### 3. Propose the non-AI baseline

Rule, search, form, canned query, process change, off-the-shelf product.

**Done when** there is a concrete alternative and what it does not solve. If it is enough, recommend it and stop.

### 4. Define the role per action

| Role | The AI | Needs |
|---|---|---|
| Suggests | Proposes; the person decides | A screen that makes disagreeing easy |
| Answers | Talks to the user | Source, refusal, a path to a person |
| Decides | Classifies or routes on its own | Error measurement, review of low confidence |
| Executes | Changes state | Authorization in code, limit, approval, audit log, rollback |

Start at the lowest role that solves the problem; move up with evidence.

**Done when** every action has a role, a limit and someone who validates it.

### 5. Choose the knowledge source

| Situation | Source |
|---|---|
| No proprietary data | The model alone |
| Exact or current value | SQL or API |
| Text that fits in the context and rarely changes | Direct context |
| Large, changing text, with per-document permissions | RAG |

Read [references/knowledge.md](references/knowledge.md) if there is proprietary knowledge.

**Done when** the choice cites size, change frequency and permissions. If the user has already chosen, show the comparison once and respect the decision.

### 6. Choose the execution flow

By the tolerable wait and by what happens if the client leaves. Read [references/execution.md](references/execution.md).

**Done when** the choice also says how an error ends.

### 7. Estimate cost

`requests per month × (input tokens × price + output tokens × price) × average attempts`. Prices only from a current source, with a date.

**Done when** every number has a source or is marked "to measure".

### 8. Design the cheapest experiment

What could **overturn** the decision? Usually 30 real labeled cases with the baseline alongside.

**Done when** there is a measure, a threshold set before running, and a deadline given by the user.

## Deliverable

`ai-feature-brief.md`, from [assets/brief.md](assets/brief.md), at most two pages. Name tools only after the role, and only if the user needs to choose one now. Write no code.

Next: `documentation-and-adrs` if the decision is hard to reverse; `spec-driven-development` to turn it into requirements. If they are not installed, the brief is enough.
