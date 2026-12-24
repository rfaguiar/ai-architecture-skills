# Items: model access and cache

## Access · go deeper with `audit-llm-calls`

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| A1 | Does the business rule ask for a capability, not a physical model? | Model names, SDK imports | A single place knows the SDK | Model name only in configuration or at the edge |
| A2 | Does every call have a timeout shorter than the client's? | Client creation, proxy | An explicit value on both sides | Timeout set in the gateway |
| A3 | Does only one layer retry, with a limit? | SDK, decorator, gateway, queue | Attempts per layer; the others at 1 | SDK default turned off in another file |
| A4 | Does the backup model's output go through the same validation? | After the call | Validation after **any** model | Validation done by the caller |
| A5 | Do 401 and 403 raise an alert instead of silently falling back? | Exception handling | A branch of their own | Alert done by a log rule |
| A6 | Without AI, does the user see something defined? | Last `except`, the screen | Degraded mode with a test | — |
| A7 | Are keys kept out of the code and the logs? | Configuration, history, logs | Variable or vault; one key per application | Invalid example key |
| A8 | Is an interrupted stream noticed and not saved as complete? | Generator, consumer | Final event, partial marker | — |

## Cache · go deeper with `calibrate-llm-cache`

| # | Question | Where to look | Enough evidence | Common false positive |
|---|---|---|---|---|
| C1 | Does the key carry tenant and permissions, taken from the session? | Key function | Field in the key or a separate namespace | One database or prefix per customer |
| C2 | Does the key change with prompt, rules, model and schema? | Key function | Hash of the content | Cache cleared on every deploy: confirm |
| C3 | Does it store only valid, trusted answers? | Before writing | Validation before the write | — |
| C4 | Was the semantic threshold measured with domain pairs? | Configuration, tests | Labeled set and result | — |
| C5 | Does a corrupt or unavailable cache become a miss? | Read path | Handling with a test | The library already handles it: confirm for the version |
| C6 | Are answers with live data kept out of the cache? | Cached routes | Explicit list | Short TTL accepted by the owner |

## Map

| # | Question | Go deeper with |
|---|---|---|
| M1 | Is there a module almost everything imports that changes a lot? Are there cycles? | `measure-coupling`, then `refactor-to-decouple` |
| M2 | Are the role of the AI and who answers for it written down? | `design-ai-feature` |
