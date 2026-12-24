# Changelog

This project follows [Semantic Versioning](https://semver.org/). For a skill, a breaking change is one that changes what it delivers or the format of its scripts' input and output.

## [1.0.0] - 2026-12-24

First public release: twelve skills, ported to English from Portuguese originals that were evaluated while three sample AI applications were built.

### Skills

- `design-ai-feature`, `audit-llm-calls`, `calibrate-llm-cache`, `authorize-agent-tools`, `test-ai-contracts`, `measure-coupling`, `refactor-to-decouple`, `audit-ai-telemetry`, `eval-gate`, `red-team-ai-app`, `review-ai-architecture` and `diagnose-rag`.
- Each has eval scenarios with planted defects and pass-or-fail graders. Skills with scripts ship their tests.

### Tooling

- `validate` workflow on every push and pull request: script tests on Linux and Windows with Python 3.11 to 3.13, a repository validator, a test per scenario that its planted defect still reproduces, and listing checks for the `skills` CLI and the Claude Code plugin marketplace.
- `agent-eval` workflow, run by hand: trigger prompts and one scenario per skill, run with and without the skill and graded blind by a model.
- Claude Code plugin marketplace manifest in `.claude-plugin/marketplace.json`.

### Evaluation

- Triggering 26 of 26, and 44 of 45 criteria with the skill vs 36 of 45 without. See [docs/evaluation.md](docs/evaluation.md).

[1.0.0]: https://github.com/rfaguiar/ai-architecture-skills/releases/tag/v1.0.0
