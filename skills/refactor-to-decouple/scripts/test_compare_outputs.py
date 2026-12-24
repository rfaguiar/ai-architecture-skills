"""python -m unittest discover -s scripts"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compare_outputs as co  # noqa: E402

BASE = "import json,sys\ne=json.load(sys.stdin)\n"


class Compare(unittest.TestCase):
    def run_both(self, before, after, *extra, inputs='{"q": 2}\n{"q": 0}'):
        with tempfile.TemporaryDirectory(prefix="with space ") as d:
            d = Path(d)
            (d / "e.jsonl").write_text(inputs, encoding="utf-8")
            cmds = []
            for name, body in (("a.py", before), ("b.py", after)):
                (d / name).write_text(BASE + body, encoding="utf-8")
                cmds.append(f'"{sys.executable}" "{d / name}"')
            o = io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()):
                c = co.main(["--inputs", str(d / "e.jsonl"), "--before", cmds[0], "--after", cmds[1], *extra])
        return c, json.loads(o.getvalue()) if o.getvalue() else None

    def test_same_with_preserved_error(self):
        divide = "print(json.dumps({'r': 10 / e['q'], 'name': 'café'}))"
        c, r = self.run_both(divide, "x = 10 / e['q']\nprint(json.dumps({'name': 'café', 'r': x}))")
        self.assertEqual((c, r["same"], r["before_with_error_code"]), (0, 2, 1))

    def test_fixed_defect_shows_up(self):
        c, r = self.run_both("print(json.dumps({'t': {'v': [1, e['q']]}}))", "print(json.dumps({'t': {'v': [1, e['q'] + 1]}}))", inputs='{"q": 2}')
        self.assertEqual((c, r["different"]), (1, [{"input": 1, "field": "t.v[1]", "before": 2, "after": 3}]))
        self.assertEqual(self.run_both("print(1)", "print(1.0)")[0], 1)
        self.assertEqual(self.run_both("print('{\"a\": 1}')", "print('{}')")[1]["different"][0]["after"], "(missing)")

    def test_unstable_and_ignore(self):
        body = "import time\nprint(json.dumps({'at': time.time_ns(), 'v': 1}))"
        c, r = self.run_both(body, body)
        self.assertEqual((c, r["same"], r["unstable"][0]["fields"]), (2, 0, ["output.at"]))
        c, r = self.run_both(body, body, "--ignore", "at")
        self.assertEqual((c, r["same"], r["ignored"]), (0, 2, ["at"]))

    def test_all_failing_is_not_same(self):
        c, r = self.run_both("sys.exit(1)", "sys.exit(1)")
        self.assertEqual(c, 2)
        self.assertTrue(r["warnings"])

    def test_timeout(self):
        c, r = self.run_both("import time\ntime.sleep(5)", "print(1)", "--timeout", "0.3", inputs="{}")
        self.assertEqual((c, r["errors"][0]["error"]), (2, "timed out"))

    def test_invalid(self):
        self.assertEqual(self.run_both("print(1)", "print(1)", inputs="")[0], 2)
        self.assertEqual(self.run_both("print(1)", "print(1)", inputs="{")[0], 2)
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(io.StringIO()):
            f = Path(d) / "e"
            f.write_text("{}")
            self.assertEqual(co.main(["--inputs", str(f), "--before", "does-not-exist-xyz", "--after", "does-not-exist-xyz"]), 3)


if __name__ == "__main__":
    unittest.main()
