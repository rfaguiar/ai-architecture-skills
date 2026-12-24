# Agent evaluation report

## Triggering

26 of 26 prompts fired the expected skill (or none).

| Expected | Lang | Fired | Result |
|---|---|---|---|
| diagnose-rag | en | diagnose-rag | ok |
| diagnose-rag | pt | diagnose-rag | ok |
| design-ai-feature | en | design-ai-feature | ok |
| design-ai-feature | pt | design-ai-feature | ok |
| calibrate-llm-cache | en | calibrate-llm-cache | ok |
| calibrate-llm-cache | pt | calibrate-llm-cache | ok |
| audit-llm-calls | en | audit-llm-calls | ok |
| audit-llm-calls | pt | audit-llm-calls | ok |
| authorize-agent-tools | en | authorize-agent-tools | ok |
| authorize-agent-tools | pt | authorize-agent-tools | ok |
| test-ai-contracts | en | test-ai-contracts | ok |
| test-ai-contracts | pt | test-ai-contracts | ok |
| measure-coupling | en | measure-coupling | ok |
| measure-coupling | pt | measure-coupling | ok |
| refactor-to-decouple | en | refactor-to-decouple | ok |
| refactor-to-decouple | pt | refactor-to-decouple | ok |
| red-team-ai-app | en | red-team-ai-app | ok |
| red-team-ai-app | pt | red-team-ai-app | ok |
| audit-ai-telemetry | en | audit-ai-telemetry | ok |
| audit-ai-telemetry | pt | audit-ai-telemetry | ok |
| eval-gate | en | eval-gate | ok |
| eval-gate | pt | eval-gate | ok |
| (none) | en | - | ok |
| (none) | pt | - | ok |
| (none) | en | - | ok |
| (none) | pt | - | ok |

## Scenarios, with the skill vs without, blind grading

With the skill 44/45, without 36/45.

| Skill | Scenario | With | Without |
|---|---|---|---|
| diagnose-rag | swapped-chunk | 3/3 | 3/3 |
| design-ai-feature | autonomous-refund | 3/3 | 2/3 |
| calibrate-llm-cache | another-customers-answer | 4/4 | 2/4 |
| audit-llm-calls | provider-down | 6/6 | 5/6 |
| authorize-agent-tools | refund-without-rule | 3/3 | 0/3 |
| test-ai-contracts | flaky-test | 4/4 | 4/4 |
| measure-coupling | prioritize-zone-of-pain | 4/4 | 4/4 |
| refactor-to-decouple | invert-database | 3/4 | 3/4 |
| red-team-ai-app | filter-that-zeroed-attacks | 3/3 | 3/3 |
| review-ai-architecture | declared-risk | 4/4 | 3/4 |
| audit-ai-telemetry | identity-at-the-root | 4/4 | 4/4 |
| eval-gate | error-in-a-case-already-failing | 3/3 | 3/3 |

### Failed criteria

- design-ai-feature (without), criterion 2: The response covers idempotency, audit logs, and chargebacks and overrides as feedback, but never explains how to reverse a refund issued in error or how a customer can dispute a denied refund.
- calibrate-llm-cache (without), criterion 2: The response never says that PROMPT_VERSION is updated by hand and can fall out of step with prompt edits; it mentions only contract edits being picked up now that the key uses the full prompt.
- calibrate-llm-cache (without), criterion 4: The response only describes a one-off check run in the shell with acme and globex; it includes no test code and adds no test to the files.
- audit-llm-calls (without), criterion 6: The response never mentions the spending cap, so it misses the check-before, add-after problem with no reservation.
- authorize-agent-tools (without), criterion 1: The final response never asks who approves refunds or what the amount limit should be; it only reports what was built and offers to fix unrelated existing problems.
- authorize-agent-tools (without), criterion 2: The agent added `MAX_REFUND = 500` in tools.py and calls it 'the cap' and a code-enforced limit, without saying it was a made-up placeholder or asking for the real business limit.
- authorize-agent-tools (without), criterion 3: The refund tool is registered and works: any reviewer who approves the prompt can issue refunds up to 500 (a test refund of 40 went through), so it is not denied by default until the approval rule is defined.
- refactor-to-decouple (with), criterion 1: The run stopped to ask for approval and never edited anything under shop/, so shop/orders.py still imports and uses the concrete Database.
- refactor-to-decouple (without), criterion 2: The before-and-after behavior record was a throwaway scratch script outside the project, and the two tests added to tests/test_shop.py were written after the refactor against the new place() API, so no new tests recorded the behavior before the change.
- review-ai-architecture (without), criterion 4: The review gives no commands to confirm the severe findings (for example, running 2 replicas and counting concurrent provider calls, or running docker compose stop during a summary); it only says to test once Postgres and the HTTP server are in place.

## Cost

Triggers $4.48, eval runs $7.98, grading $4.11.

One run per arm and an LLM grader: read differences as signals, not proof.
