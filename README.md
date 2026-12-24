# AI Architecture Skills

Agent skills for architecting production AI systems: LLM call resilience, RAG diagnosis, semantic caching, eval quality gates, agent tool authorization, AI telemetry, red teaming and coupling metrics.

> **Work in progress.** Skills are being ported to English one at a time. The first release, `v1.0.0`, will include all twelve.

## Install

```bash
npx skills add rfaguiar/ai-architecture-skills
```

Install a single skill:

```bash
npx skills add rfaguiar/ai-architecture-skills --skill diagnose-rag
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

## Repository layout

```
skills/<name>/
├── SKILL.md       # instructions the agent follows
├── references/    # material loaded on demand
├── scripts/       # dependency-free Python helpers, with tests
└── evals/         # scenarios with planted defects and grading criteria
```

Run a skill's script tests:

```bash
python -m unittest discover -s skills/diagnose-rag/scripts
```

## License

[MIT](LICENSE)
