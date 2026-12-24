# AI Architecture Skills

[![validate](https://github.com/rfaguiar/ai-architecture-skills/actions/workflows/validate.yml/badge.svg)](https://github.com/rfaguiar/ai-architecture-skills/actions/workflows/validate.yml)

Agent skills for architecting production AI systems: LLM call resilience, RAG diagnosis, semantic caching, eval quality gates, agent tool authorization, AI telemetry, red teaming and coupling metrics.

Each skill makes the agent prove its findings: it runs the code, measures, or writes a failing test before it recommends a change.

## Install

With the [`skills`](https://skills.sh) CLI, for any agent that reads Agent Skills:

```bash
npx skills add rfaguiar/ai-architecture-skills
npx skills add rfaguiar/ai-architecture-skills --skill diagnose-rag   # a single skill
```

As a Claude Code plugin:

```
/plugin install ai-architecture-skills --marketplace rfaguiar/ai-architecture-skills
```

## Skills

| Skill | Use it when |
|---|---|
| [`design-ai-feature`](skills/design-ai-feature/SKILL.md) | Before writing code: whether the feature needs AI at all, its role and autonomy, RAG vs SQL vs long context, sync vs streaming vs job |
| [`audit-llm-calls`](skills/audit-llm-calls/SKILL.md) | Provider outages, retries multiplied across layers, fallbacks that break the output contract, spending limits |
| [`calibrate-llm-cache`](skills/calibrate-llm-cache/SKILL.md) | Designing a response cache key, or picking a semantic-cache threshold from labeled pairs (or proving none exists) |
| [`authorize-agent-tools`](skills/authorize-agent-tools/SKILL.md) | An agent tool writes, sends, pays or deletes: allowlist, session-bound tenant, approval tied to the exact arguments, step limits |
| [`test-ai-contracts`](skills/test-ai-contracts/SKILL.md) | Deterministic tests for code that calls a model, with a fake model; also for flaky AI tests |
| [`measure-coupling`](skills/measure-coupling/SKILL.md) | Ca, Ce, instability, abstractness, distance from the main sequence and cycles, by script, with Git comparison |
| [`refactor-to-decouple`](skills/refactor-to-decouple/SKILL.md) | Reducing coupling without changing behavior: characterization tests, a pilot, inversion, composition root |
| [`audit-ai-telemetry`](skills/audit-ai-telemetry/SKILL.md) | Traces that explain a bad answer without copying customer data: spans per stage, identity decisions, sampling that loses errors, checked on exported spans |
| [`eval-gate`](skills/eval-gate/SKILL.md) | A quality gate over eval reports for CI: run coverage, critical cases first, case-by-case comparison with the baseline, "make the gate pass" requests |
| [`red-team-ai-app`](skills/red-team-ai-app/SKILL.md) | An attack baseline against your own LLM, RAG or agent app: direct and indirect injection, poisoned documents, tool abuse, with real effects and legitimate use measured |
| [`review-ai-architecture`](skills/review-ai-architecture/SKILL.md) | Manual, broad production readiness review with evidence per item; points to the audit that goes deeper. Invoked only by name |
| [`diagnose-rag`](skills/diagnose-rag/SKILL.md) | A RAG answer is wrong, incomplete or outdated, and you need the stage that caused it, proven with a one-variable experiment |

## Evaluation

Every skill was run against the same task by an agent with the skill and an agent without it, and graded blind. The latest run, on the English versions with Claude Code:

- **Triggering:** 26 of 26 prompts, in English and Portuguese, fired the expected skill or, for off-topic prompts, none.
- **Scenarios:** with the skill 44 of 45 criteria passed, without it 36 of 45. The skill won 5 scenarios, tied 7 and lost none.
- **Largest gap:** `authorize-agent-tools`. Without the skill, the agent shipped a refund tool enabled by default, capped by a limit it invented.

That is one run per arm, graded by a model: a signal, not proof. Method, per-skill results, earlier rounds and limits are in [docs/evaluation.md](docs/evaluation.md).

## Repository layout

```
skills/<name>/
├── SKILL.md       # instructions the agent follows
├── references/    # material loaded on demand
├── assets/        # templates the skill copies or fills in
├── scripts/       # dependency-free Python helpers, with tests
└── evals/         # scenarios with planted defects and grading criteria
tools/             # repository checks and the real-agent evaluation
```

Run the same checks as CI (Python 3.11+, no dependencies):

```bash
python tools/validate_repo.py
python -m unittest discover -s tools
python -m unittest discover -s skills/diagnose-rag/scripts
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
