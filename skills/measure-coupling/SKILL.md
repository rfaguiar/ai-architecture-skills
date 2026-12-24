---
name: measure-coupling
description: >
  Measures coupling between modules with a script: Ca, Ce, instability, abstractness, distance from the main sequence
  and cycles, and compares with a Git revision. Use for "measure coupling", "circular dependencies", "zone of pain",
  "which modules are the most coupled", "did coupling get worse?", "I touch this and the system breaks", "coupling metrics",
  "dependency graph", "afferent/efferent coupling". Only measures and prioritizes; does not change code.
---

# Measure coupling

The script computes; you interpret. Every number in the report comes from the JSON, because estimating by reading files spends context and changes on every run.

`${CLAUDE_SKILL_DIR}` is this skill's folder. If it is not set, use the path where this file is. Python 3.11+, no dependencies.

## Flow

### 1. Scope

Identify the code folder and the language. The script measures Python and TypeScript/JavaScript (including Vue and Svelte). For another language, stop, say there is no measurement and suggest the ecosystem's tool (jdeps, NDepend, `go list`, deptrac); do not replace it with an estimate.

With more than 150 modules, measure first with `--group folder` and propose a cut by domain.

**Done when** folder, language and granularity are written down.

### 2. Measure

```bash
python "${CLAUDE_SKILL_DIR}/scripts/measure.py" <folder> --output <temp>/current.json
```

| Option | When |
|---|---|
| `--changes 180` | There is Git: shows how many commits touched each module. Prioritize what is coupled **and** changes |
| `--group folder` | Large project |
| `--exclude "generated/*"` | Generated code. Repeat the option for several |
| `--with-tests` | The question involves the tests, ignored by default |

Write the JSON outside the repository, unless the user wants to keep it.

**Done when** the exit code is 0 and you read the warnings. Many imports without a matching file indicate the wrong folder or an unresolved alias: fix it before going on.

### 3. Compare, if the request involves time

```bash
python "${CLAUDE_SKILL_DIR}/scripts/measure.py" <folder> --ref <revision> --output <temp>/before.json
python "${CLAUDE_SKILL_DIR}/scripts/compare.py" <temp>/before.json <temp>/current.json
```

Use the same options in both measurements. For "two weeks ago", find the revision with `git rev-list -1 --before="2 weeks ago" HEAD`. The working tree is not touched.

**Done when** each module mentioned has its before and after values.

### 4. Interpret the top ten

Read [references/interpretation.md](references/interpretation.md), open each module and classify it: stable contract, stable concrete (zone of pain), composition root, types or constants only, unused abstraction.

**Done when** each of the ten has a classification and `file:line` evidence.

### 5. Report

In the response, unless a file is requested:

```markdown
**Scope:** folder, language, granularity, revision, total modules
**Where to start:** one or two modules, and why
| Module | Ca | Ce | D | Classification | Evidence |
**Cycles:** the path of each one
**What changed:** only if there was a comparison
**Accepted exceptions:** high by design, such as the composition root
**Limits:** what this analysis does not see; how many modules were left out of the table
```

A module that left the table may only have dropped in position. Look for it in the JSON before saying it improved.

**Done when** every number in the text exists in the JSON.

## Limits to state

- The number indicates where to look. There is no universal cutoff, and different projects do not compare.
- Shared databases, events, HTTP, dynamic imports and injection by name are left out.
- Type-only imports (`TYPE_CHECKING`, `import type`) count in Ca and Ce, not in cycles.
- In TypeScript the extraction reads text: it does not follow `extends` in `tsconfig` nor imports built at runtime.

If asked to reduce coupling, use the `refactor-to-decouple` skill, if installed; this one does not change code. To block cycles in CI, `compare.py --fail-if new-cycle` exits with 1; `dependency-cruiser` or `import-linter` do this with per-layer rules.
