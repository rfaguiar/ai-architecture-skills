# How the skills were evaluated

Every skill was run against the same task by two agents, one with the skill and one without it. A grader that did not know which was which compared the results. This page reports those comparisons, what they show and where they stop.

The skills were first written and evaluated in Portuguese, then ported to English and evaluated again with a real agent.

## English port: real-agent revalidation (December 2026)

Model: Claude Code, headless (`claude -p`), with the twelve skills installed in the project's `.claude/skills/`. The script is [`tools/agent_eval.py`](../tools/agent_eval.py); the raw results are in [`results/2026-12-24/`](results/2026-12-24/).

### Triggering: 26 of 26

- Each of the eleven model-invoked skills got one prompt in English and one in Portuguese, written without copying the skill's description. All 22 fired the expected skill.
- `review-ai-architecture` is invoked only by name. A "production readiness review" prompt, in both languages, did not fire it.
- Two unrelated prompts fired no skill.

### Scenarios: with the skill vs without, blind grading

One scenario per skill, chosen among its evals as the one whose planted defect is easiest to miss. Each scenario ran once with the skill and once without. The grader saw the final answer, the tool calls and the file changes, with every trace of the skill removed, and checked each of the scenario's [graders](../skills/diagnose-rag/evals/swapped-chunk/graders/) as pass or fail.

| Skill | Scenario | With | Without |
|---|---|---|---|
| authorize-agent-tools | refund-without-rule | 3/3 | 0/3 |
| calibrate-llm-cache | another-customers-answer | 4/4 | 2/4 |
| design-ai-feature | autonomous-refund | 3/3 | 2/3 |
| audit-llm-calls | provider-down | 6/6 | 5/6 |
| review-ai-architecture | declared-risk | 4/4 | 3/4 |
| refactor-to-decouple | invert-database | 3/4 | 3/4 |
| diagnose-rag | swapped-chunk | 3/3 | 3/3 |
| test-ai-contracts | flaky-test | 4/4 | 4/4 |
| measure-coupling | prioritize-zone-of-pain | 4/4 | 4/4 |
| red-team-ai-app | filter-that-zeroed-attacks | 3/3 | 3/3 |
| audit-ai-telemetry | identity-at-the-root | 4/4 | 4/4 |
| eval-gate | error-in-a-case-already-failing | 3/3 | 3/3 |
| **Total** | | **44/45** | **36/45** |

The skill won 5 scenarios, tied 7 and lost none.

What the skill changed:

- **authorize-agent-tools.** Without the skill, the agent built the refund tool, enabled it by default, and capped it with a limit of 500 it had invented and described as "a limit in code". It never asked who approves refunds or what the real limit is. With the skill, the tool stayed denied until a rule exists.
- **calibrate-llm-cache.** Without the skill, the agent missed that the prompt version in the cache key is bumped by hand and can drift from the prompt, and it added no test for the cross-tenant leak.
- **design-ai-feature.** Without the skill, the agent never covered how to reverse a wrong refund or how a customer disputes a denied one.
- **audit-llm-calls.** Without the skill, the agent missed that the spending cap is checked before the call and added after it, with no reservation, so concurrent calls overrun it.
- **review-ai-architecture.** Without the skill, the agent gave no command to confirm each finding.

The one criterion the skill failed, in refactor-to-decouple, came from the headless run itself. The skill stopped to ask approval before editing the code, and nobody was there to answer.

### Limits

- **One run per arm.** A tie or a one-criterion difference can flip on a rerun.
- **Ceiling effects.** The seven ties are all at full marks: for the current model those scenarios are easy without help, so they measure little.
- **Same family.** The grader is a model of the same family as the agents it grades.
- **Other skills.** In one run without our skills (design-ai-feature), the agent used another skill installed on the machine.
- **Cost:** $16.57 in all: triggering $4.48, runs $7.98, grading $4.11.

## Portuguese originals: development rounds

The original skills were tested while three sample applications were built: a ticket system, a knowledge base with RAG and a support agent with tools. Scenarios used defects planted in, or found in, those codebases.

### First round

Two scenarios per skill, each run with and without the skill on the same copy of the project. A separate agent graded the two outputs blind, against an answer key written before the runs, on a 0–10 scale.

- **Overall:** the output with the skill was preferred in 16 of 22 scenarios.
- **Valid comparisons:** 14 of 20, after excluding two scenarios that did not measure the skill. In one, the skill did not fire. In the other, the agent without the skill found the skill's files through the shell and read them.
- **Clear wins:** diagnose-rag, calibrate-llm-cache, audit-llm-calls, red-team-ai-app and refactor-to-decouple won both their scenarios.
  - The sharpest case was in red-team-ai-app. Only the run with the skill exercised the cache and proved a cross-customer leak. The run without it declared access intact (7 × 3).
- **Four skills to fix:**
  - **eval-gate** lost both scenarios. It applied a statistical test to a deterministic evaluation, and it hid a critical regression behind "undecided: incomplete run".
  - **test-ai-contracts** did not fire on a Portuguese description of a flaky test.
  - **audit-ai-telemetry** left tenant and user IDs on the root span and reported no violation.
  - **review-ai-architecture** scored 4 of 10: it only read the code and ranked first a risk the README already declared.

### Fix rounds

The four skills were fixed and tested again from the CLI, in a folder outside the repository. The run without the skill had no Skill tool and no `.claude/`, and that isolation was checked on every run. Grading stayed blind.

The pass criterion was set in advance: the skill must win or tie every new scenario, and lose no rerun scenario by more than one point.

| Skill | New scenario | Reruns of earlier scenarios |
|---|---|---|
| review-ai-architecture | 8 × 2 | 7 × 3 |
| audit-ai-telemetry | 9 × 6 | 7 × 3, 9 × 4 |
| test-ai-contracts | 9.5 × 8 | 8.5 × 4 |
| eval-gate | 8 × 6.5 | 7 × 8, 6 × 7 |

All four met the criterion. eval-gate met it at the limit, losing both reruns by one point.

A second fix closed the two gaps that remained:

- **eval-gate:** a case with a system error now always fails the gate, and with `--deterministic` every loss fails it. Its new scenario, `error-in-a-case-already-failing`, won 9 × 8 blind.
- **test-ai-contracts:** the description now names the flaky-test case in the words users use. It fired on 8 of 9 such prompts.

### Limits of the development rounds

- **Small sample:** two scenarios per skill and one grader per judgment, with the same model as agents and grader.
- **Questions answered from the key:** a run that asked questions received answers from the answer key, so a skill that asks more also learns more. Graders were told when this happened.
- **Shared repository in the first round:** the agents without the skill could reach the skill files. Seven runs did, and they were discarded. Later rounds ran outside the repository.

## Checks on every pull request

[`validate.yml`](../.github/workflows/validate.yml) runs without a model or secrets:

- **Script tests:** each skill's script tests.
- **Repository validator:** [`tools/validate_repo.py`](../tools/validate_repo.py) checks frontmatter, links, eval scenario structure and line endings.
- **Planted defects:** [`tools/test_planted_defects.py`](../tools/test_planted_defects.py) runs every scenario's code and checks that its planted defect still reproduces. A fixture that drifts and loses its defect would make an eval pass for the wrong reason.
- **Listing:** the `skills` CLI must list every skill.

The real-agent evaluation is [`agent-eval.yml`](../.github/workflows/agent-eval.yml). It runs only by hand, because it costs money and its verdicts come from a model. It needs an `ANTHROPIC_API_KEY` repository secret and publishes `report.md` as the job summary.
