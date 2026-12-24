"""python -m unittest discover -s tools: each test injects one defect into a valid repo and expects the validator to catch it."""
import contextlib
import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import validate_repo  # noqa: E402

SKILL = """---
name: demo-skill
description: >
  Does a demo thing. Use for "demo".
---

# Demo

Read [the reference](references/notes.md).
"""
PROMPT = """---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

do the demo thing

Input files: cases.jsonl, report.json
"""
GRADER = "---\ntype: llm\nfocus: trace\nweight: 1\n---\n\nThe response does the demo thing\n"


def write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


class T(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        s = self.root / "skills" / "demo-skill"
        write(s / "SKILL.md", SKILL)
        write(s / "references" / "notes.md", "# Notes\n")
        c = s / "evals" / "demo-case"
        write(c / "case.yaml", 'schema_version: "1.1"\nname: demo-case\nexpected_outcome: |\n  Does it.\ncontext:\n  scaffold_script: place-files.sh\n')
        write(c / "prompt.md", PROMPT)
        write(c / "graders" / "01-does-it.md", GRADER)
        write(c / "place-files.sh", validate_repo.PLACE)
        ds = '{"id": "a-01"}\n'
        write(c / "files" / "cases.jsonl", ds)
        write(c / "files" / "report.json", json.dumps({"version": 1, "dataset_hash": hashlib.sha256(ds.encode()).hexdigest(), "cases": []}))
        self.s, self.c = s, c

    def problems(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = validate_repo.main(["--root", str(self.root)])
        return code, validate_repo.check(self.root)

    def assertCaught(self, fragment):
        code, P = self.problems()
        self.assertEqual(code, 1, P)
        self.assertTrue(any(fragment in x for x in P), P)

    def test_valid_repo_passes(self):
        self.assertEqual(self.problems(), (0, []))

    def test_name_differs_from_folder(self):
        write(self.s / "SKILL.md", SKILL.replace("name: demo-skill", "name: other"))
        self.assertCaught("does not match the folder")

    def test_description_too_long(self):
        write(self.s / "SKILL.md", SKILL.replace("Does a demo thing.", "x" * 1100))
        self.assertCaught("limit is 1024")

    def test_broken_link(self):
        (self.s / "references" / "notes.md").unlink()
        self.assertCaught("broken link references/notes.md")

    def test_input_file_missing_and_unlisted_file(self):
        (self.c / "files" / "report.json").rename(self.c / "files" / "other.json")
        code, P = self.problems()
        self.assertTrue(any("input file report.json" in x for x in P) and any("other.json: present but not listed" in x for x in P), P)

    def test_dataset_hash_mismatch(self):
        write(self.c / "files" / "cases.jsonl", '{"id": "a-02"}\n')
        self.assertCaught("dataset_hash does not match")

    def test_crlf(self):
        (self.c / "prompt.md").write_bytes(PROMPT.replace("\n", "\r\n").encode())
        self.assertCaught("CRLF")

    def test_grader_without_frontmatter_or_empty(self):
        write(self.c / "graders" / "02-x.md", "just text\n")
        self.assertCaught("grader needs frontmatter")
        write(self.c / "graders" / "02-x.md", GRADER.replace("The response does the demo thing", ""))
        self.assertCaught("empty criterion")

    def test_case_name_and_schema(self):
        write(self.c / "case.yaml", "name: wrong\n")
        code, P = self.problems()
        self.assertTrue(any("schema_version" in x for x in P) and any("name does not match" in x for x in P), P)

    def test_altered_place_script(self):
        write(self.c / "place-files.sh", "#!/bin/sh\nrm -rf .\n")
        self.assertCaught("standard copy script")

    def test_no_evals(self):
        shutil.rmtree(self.s / "evals")
        self.assertCaught("no eval scenarios")

    def test_apostrophe_in_file_name(self):
        write(self.c / "graders" / "03-the-user's.md", GRADER)
        self.assertCaught("apostrophe")


if __name__ == "__main__":
    unittest.main()
