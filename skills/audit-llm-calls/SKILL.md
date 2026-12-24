---
name: audit-llm-calls
description: >
  Audits and fixes the path of calls to AI models: provider coupling, timeouts, retries multiplied across
  layers, fallbacks that break the contract, degraded mode, budgets and limits. Use for "what if OpenAI goes down?",
  "switch providers", "we're locked into OpenAI", "model fallback", "the AI bill blew up", "per-customer limit",
  "streaming cuts off midway", "LLM bill", "LLM timeout", "retry LLM", "provider lock-in", "AI gateway", "LiteLLM".
---

# Audit calls to models

Follow the **whole** call, from the application to the provider. The worst defects do not show up in a single file: three attempts in each of three layers become 27 calls; the backup model answers 200 in a format the application cannot read; the fallback hides an invalid key for weeks. "Add retry and fallback" without this map usually makes the system worse.

If the request is only to add a fallback, do steps 2 to 5 for that call and deliver the code with validation and a test.

## Flow

### 1. Inventory

Search for SDK imports, framework clients, HTTP calls to providers and physical model names. Do not print `.env` or keys.

**Done when** every call site is on the map, with operation, model and file:line.

### 2. Trace the layers

For each call: application, framework, SDK, gateway, proxy. Read the retry and timeout defaults **in the installed version**, not from memory: many SDKs retry on their own. Where to look: [references/sdk-defaults.md](references/sdk-defaults.md).

**Done when** each layer has attempts and timeout, or "unknown".

### 3. Compute the worst case

Write the map as JSON (format in `--help`) and run:

```bash
python ${CLAUDE_SKILL_DIR}/scripts/worst_case.py map.json
```

`attempts` includes the first one. Unknown is `null`. Record the fallback at the layer where it happens. The result is the upper bound: if the backup answers right away, the real number is lower. State both scenarios: only the primary down, and both down.

**Done when** each operation has the number of calls, the maximum time and the comparison with the client's timeout.

### 4. Check the backup's contract

The backup must accept the same schema, the same tools, the same context window and the same language. Its output goes through the **same validation**; if it fails, explicit degraded mode. A 200 proves nothing.

**Done when** each fallback has a test with a malformed response, such as JSON inside code fences, or a finding.

### 5. Classify the failures

| Failure | Retry? | Another model? | Note |
|---|---|---|---|
| Timeout, 5xx, connection | Yes, in **one** layer, with exponential backoff and jitter | After the attempts | With external side effects, requires idempotency |
| 429 | Honor the reported delay | Only with confirmed quota | Separate "too fast" from "out of credit" |
| 401, 403 | No | Not silently | It is configuration: alert |
| 400, unsupported parameter | No | Only if the backup accepts it | |
| Output outside the schema | Once, if cheap | Yes, with validation | Otherwise, degrade |
| Context window exceeded | Not as is | With a larger window | Reduce the context |
| Model refusal | No | No | It is a result, not a failure |
| Interrupted streaming | Not automatically | No | Mark as partial |

**Done when** each applicable row has the current behavior, with file:line, and the desired one.

### 6. Audit limits

Where does the identity come from, is there a per-request cap, is the spend reserved **before** the call, what happens when the limit is exceeded? Checking before and recording after lets concurrent calls go past the cap. Read [references/budget.md](references/budget.md).

If the user asks for a limit without stating the value, ask for **the value, the period, per whom (customer, feature, team), who owns it and what happens when it is exceeded**. Do not invent a number, not even as a configuration default.

**Done when** the behavior under concurrent calls is described.

### 7. Recommend the smallest change

In this order: your own interface in code; a library; a gateway. A gateway only if there are several services or central control: see [references/gateway.md](references/gateway.md).

**Done when** the recommendation also says what gets worse with it.

## Confirmations

Ask before switching model or provider, changing a shared gateway, causing failures in a real environment or calling a paid model. Tests use fake providers.

## Deliverable

1. Map: operation, model, layers, worst-case calls, worst-case time.
2. Findings by impact: defect, `file:line`, what the end user sees, smallest fix.
3. What remained unknown and how to find out.

Fix only if asked. A tested fallback guarantees shape, not quality: say that the backup still needs to be evaluated with real cases. Agent step limits belong to `authorize-agent-tools`, if installed.
