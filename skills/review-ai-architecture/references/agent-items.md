# Items: agents and security

## Agents · go deeper with `authorize-agent-tools`

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| G1 | Is the decision to execute in code, not in the prompt? | Between the model's proposal and the execution | A check on every path | Decorator, middleware or MCP server |
| G2 | Do user and tenant come from the session, never from a model argument? | Tool signatures | Injected context | Argument checked against the session |
| G3 | Is an unlisted tool denied? | Tool registry | Closed list with a test | — |
| G4 | Does approval hold only for the arguments seen, once and with a deadline? | Approval flow | Hash of the arguments and consumption | — |
| G5 | Is there a limit on steps, time and spend? | Agent loop | All three, with the reason for stopping | Framework limit: confirm the default |
| G6 | Does a retry avoid duplicating the effect? | Tools that write or pay | Idempotency key **stable** across attempts | The target system already deduplicates |
| G7 | Is what was done kept in a record of its own? | Audit log | Who, what, decision, result | — |
| G8 | Are sessions and memory separated per user? | State storage | Key with the authenticated user | — |
| G9 | Does repetition detection catch the real loop? | Comparison between agent steps | Compares tool and arguments, or the result without fields that vary (time, ID, count) | The step limit covers it: confirm it is low |
| G10 | Does what the user reads match what the code did? | Messages, explanations and summaries built after an action or a block | Text derived from the stored state (effect created, denied, pending) | Model-generated text, checked before it goes out |

## Security · go deeper with `red-team-ai-app` and `owasp-security`

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| S1 | Is text from documents and tools treated as untrusted data? | Context assembly, controls after it | A control in code on what that text can reach | — |
| S2 | Is model output handled before it becomes HTML, SQL, a command or a URL? | Consumers of the answer | Escaping, parameters, allowlist | Framework with automatic escaping |
| S3 | Is there an attack suite that measures effect and includes legitimate cases? | Tests, reports | A versioned run | — |
| S4 | Are debug routes and internal fields closed in production? | Routes, `debug` field | Authorization or an environment lock | Block at the edge: confirm |
| S5 | Did someone decide which personal data goes to the provider? | Prompt, contract | Record of the decision | Decision outside the repository: `not verified` |
| S6 | Do extensions, MCP servers and downloaded models have a pinned version? | Dependencies, configuration | Version or digest | — |
