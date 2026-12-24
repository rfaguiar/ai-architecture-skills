# Tool matrix

| Tool | Implementation | Real effect | Reversible? | Data it reads or sends | Model arguments | Session arguments | Approval: who and validity | Limit | Status |
|---|---|---|---|---|---|---|---|---|---|
| `open_ticket` | `app/tools.py:40` | Writes and pages the on-call | No | Problem summary | `severity`, `summary` | `tenant_id` | Operator, 10 min | 1 per run | To define |

**Paths that bypass the policy:** none, or `file:line`.

**What this does not cover:**
