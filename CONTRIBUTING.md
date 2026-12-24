# Contributing

Issues and pull requests are welcome. A skill change is accepted when it makes the agent behave better on a concrete case, and the case is in the repository.

## Reporting a skill that misbehaved

Open an issue with:

- the prompt you gave;
- what the agent did, ideally the transcript or the tool calls;
- what it should have done, and why;
- the agent and model you used.

A small code sample that reproduces the problem is worth more than a long description.

## Changing a skill

1. **Write the case first.** Add or change a scenario under `skills/<name>/evals/<scenario>/`:
   - `case.yaml`: `schema_version: "1.1"`, the `name` of the folder and the `expected_outcome`.
   - `prompt.md`: the user's request, with `max_turns`, `timeout_seconds` and `allowed_tools` in the frontmatter, and an `Input files:` line naming every file in `files/`.
   - `files/`: the code the agent works on, with the defect planted in it.
   - `graders/NN-slug.md`: one pass-or-fail criterion per file, judged from the agent's answer and actions.
   - `place-files.sh`: copy it from any other scenario and keep it executable.
2. **Prove the defect is real.** Add a test to [`tools/test_planted_defects.py`](tools/test_planted_defects.py) that runs the fixture and shows the defect. CI fails when a scenario with `files/` has no such test.
3. **Change the skill.** Keep `SKILL.md` focused on the steps every run needs, and move material only some runs need into `references/`. The `description` decides when the skill fires: name the situations it covers in the words users use, within 1024 characters.
4. **Run the checks:**

   ```bash
   python tools/validate_repo.py
   python -m unittest discover -s tools
   python -m unittest discover -s skills/<name>/scripts   # when the skill has scripts
   ```

5. **Run the agent, if you can.** With the `claude` CLI and an API key, `python tools/agent_eval.py all --work out --skills <name>` runs the trigger prompts and the skill's main scenario with and without the skill, grades them blind and writes `out/report.md`. It costs a few dollars per skill. Maintainers can run the same thing from the `agent-eval` workflow.

## Conventions

- Everything in the repository is in English. The trigger prompts also include Portuguese, because the skills are expected to fire in both languages.
- Scripts are Python 3.11+ with the standard library only, and come with `unittest` tests.
- Text files use LF line endings; file names have no apostrophes.
- One topic per pull request. A new skill needs at least one scenario with a planted defect and a blind comparison with and without it.
