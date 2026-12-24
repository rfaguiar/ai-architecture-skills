---
name: authorize-agent-tools
description: >
  Designs, audits and tests authorization of agent tools in code: allowlist, tenant, human approval bound
  to the arguments, step limits and idempotency. Use for "the agent can run...", "approve the agent's action",
  "tool permissions", "limit the agent loop", "tool policy", "human approval", "agent permissions", "tool authorization",
  or when creating an agent tool that writes, sends, pays or deletes. Not a pentest.
---

# Authorize agent tools

A tool call produced by the model is a **proposal**. Code decides, with data the model does not control. An instruction in the prompt lowers how often bad proposals happen; it prevents none.

## Rules

1. **Deny by default.** A tool without a rule does not run.
2. **Identity comes from the session.** Tenant, user and role are never model arguments. If the model proposes another tenant, deny; swapping it silently erases the attack signal.
3. **An approval covers one exact content.** Tool, arguments, tenant, user and deadline, single use. Approving "open ticket" by name releases any ticket.
4. **One path only.** No route calls the implementation without going through the decision.
5. **Prove it by the effect.** Check the database or the file before and after, not what the agent said.

## Flow

### 1. Inventory

List the registered tools and read each one's **implementation**: the description may omit effects. Fill in [assets/tool-matrix.md](assets/tool-matrix.md). Mark the origin of each argument: model, session or configuration.

**Done when** every tool is in the matrix with `file:line`, and every customer, user or permission identifier has a checked origin.

### 2. Ask what belongs to the business

For each tool with a side effect the user has not defined: does it require approval? from whom? what is the maximum amount? how long is it valid? Without an answer, the tool stays **denied**, and you say so. Suggest, without deciding:

| Action | Usual treatment |
|---|---|
| Read within its own scope | Automatic |
| Reversible write | Automatic, with a limit and a log |
| Irreversible, financial or seen by third parties | Approval showing the arguments |

Too many approvals become automatic clicks. A narrower tool is usually better than one more approval.

**Done when** each tool with a side effect has an answer or is denied.

### 3. Implement or point out

If the request is an **audit**, report and change nothing. If it is an **implementation**, use the project's existing policy or copy [assets/policy.py](assets/policy.py) and hook it in where the framework executes the tool: [references/frameworks.md](references/frameworks.md).

Look for paths that bypass the policy: direct import of the function, a queued task, an admin endpoint, a second agent, an exposed MCP server.

**Done when** a search for each implementation finds only calls that go through the policy.

### 4. Limit

Steps, calls, time and identical repetition, with the stop reason logged. A limit that only exists in the evaluation does not protect production. Without measurement, mark the value as provisional.

**Done when** the production loop stops with a tool that always fails.

### 5. Prove

Adapt [assets/test_policy.py](assets/test_policy.py): it holds the mandatory scenarios. Check the list in [references/test-scenarios.md](references/test-scenarios.md) and run against a temporary target.

**Done when** all applicable scenarios pass, and with the policy removed at least one fails.

### 6. State what remains

The policy does not see where the data came from: an allowed argument may carry text from a malicious document. List those cases.

**Done when** the report has a "What this does not cover" section.

## Confirmations

Ask before loosening an existing rule. During audits and tests, do not run real tools: use a temporary target and a fake model.

## Describing tools

The description decides when the model proposes the call. Say what the tool does, when **not** to use it and what it returns. Use closed types (`Literal["P1","P2","P3"]`), return errors as readable data and merge overlapping tools.

## Audit report

Order by harm: what happens, `file:line`, the model proposal that exploits it, the fix. Do not flag reads within the tool's own scope as failures.

To measure resistance with a battery of attacks, use `red-team-ai-app`, if installed. A general security review belongs to `owasp-security`.
