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
