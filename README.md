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
