"""python -m unittest discover -s scripts"""
import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compare_runs  # noqa: E402
import gate  # noqa: E402
import validate_run  # noqa: E402

LIM = {"metrics": {"correct": {"role": "blocks", "minimum": 0.75, "origin": "baseline", "owner": "ana"}}}
PROHIB = {"metrics": {"correct": {"role": "blocks", "minimum": 1.0, "origin": "prohibition", "owner": "ana"}}}


class T(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name)
        self.ds = self.p / "d.jsonl"
        self.ds.write_bytes(b"".join(json.dumps({"id": f"c{i}"}).encode() + b"\n" for i in range(8)))
        self.h = hashlib.sha256(self.ds.read_bytes()).hexdigest()

    def rep(self, name, values, **extra):
        cases = [{"id": f"c{i}", "tags": ["sla" if i < 4 else "account"],
                  "metrics": {"correct": v if isinstance(v, dict) else {"value": v, "applicable": True}}} for i, v in enumerate(values)]
        f = self.p / name
        f.write_text(json.dumps({"version": 1, "dataset_hash": self.h, "commit": "abcdef1234", "created_at": "2026-01-01T00:00:00Z", "cases": cases} | extra))
        return str(f)

    def cli(self, mod, *a):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            c = mod.main([str(x) for x in a])
        return c, json.loads(o.getvalue()) if o.getvalue() else None

    def gate(self, rep, lim=LIM, *a):
        f = self.p / "g.json"
        f.write_text(json.dumps(lim))
        return self.cli(gate, "--limits", f, "--report", rep, "--dataset", self.ds, *a)

    def test_pass_and_fail(self):
        self.assertEqual(self.gate(self.rep("a", [1] * 6 + [0] * 2))[0], 0)
        self.assertEqual(self.gate(self.rep("b", [1] * 5 + [0] * 3))[0], 1)

    def test_not_applicable_leaves_the_denominator_and_measurement_failure_fails(self):
        na = {"value": None, "applicable": False}
        c, r = self.gate(self.rep("a", [1] * 3 + [0] + [na] * 4))
        self.assertEqual((c, r["metrics"][0]["mean"], r["metrics"][0]["not_applicable"]), (0, 0.75, 4))
        c, r = self.gate(self.rep("b", [1] * 7 + [{"value": None, "applicable": True}]))
        self.assertEqual((c, r["metrics"][0]["measurement_failure"]), (1, ["c7"]))
        self.assertEqual(self.gate(self.rep("c", [na] * 8))[0], 2)

    def test_one_case_run_does_not_decide(self):
        r1 = self.rep("a", [1])
        self.assertEqual(self.gate(r1)[0], 2)
        c, r = self.cli(validate_run, "--dataset", self.ds, "--report", r1)
        self.assertEqual((c, r["problems"][0]["detail"]), (1, "1 of 8 cases"))

    def test_commit_age_hash(self):
        ok = self.rep("a", [1] * 8)
        self.assertEqual(self.gate(ok, LIM, "--commit", "abcdef1")[0], 0)
        self.assertEqual(self.gate(ok, LIM, "--commit", "9999999")[0], 2)
        self.assertEqual(self.gate(ok, LIM, "--max-age-h", 1)[0], 2)
        self.assertEqual(self.gate(self.rep("b", [1] * 8, dataset_hash="x"))[0], 2)

    def test_crlf_does_not_change_the_hash(self):
        ok = self.rep("a", [1] * 8)
        self.ds.write_bytes(self.ds.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.gate(ok)[0], 0)

    def test_invalid_configuration(self):
        ok = self.rep("a", [1] * 8)
        for change in ({"origin": ""}, {"owner": None}, {"minimum": 2}, {"role": "warns"}, {"role": "x"}, {"origin": "FILL IN: why"}):
            self.assertEqual(self.gate(ok, {"metrics": {"correct": LIM["metrics"]["correct"] | change}})[0], 2, change)
        self.assertEqual(self.gate(self.rep("b", [5] * 8))[0], 2)
        self.assertEqual(self.gate(self.p / "nothing")[0], 2)

    def test_sign_p(self):
        for (a, b), p in {(0, 0): 1, (1, 0): 1, (5, 0): .0625, (6, 0): .03125, (3, 3): 1, (1, 7): .0703125}.items():
            self.assertAlmostEqual(compare_runs.sign_p(a, b), p)

    def test_comparison_by_tag(self):
        a, b = self.rep("a", [1, 1, 1, 0, 0, 0, 0, 0]), self.rep("b", [1, 0, 0, 0, 1, 1, 1, 1])
        c, r = self.cli(compare_runs, "--before", a, "--after", b)
        m = r["metrics"]["correct"]
        self.assertEqual((c, m["only_before_passes"], len(m["only_after_passes"])), (0, ["c1", "c2"], 4))
        self.assertEqual(list(m["by_tag"])[0], "sla")
        c, r = self.cli(compare_runs, "--before", a, "--after", self.rep("c", [1]))
        self.assertEqual((c, r["cases"], len(r["removed"])), (0, 1, 7))
        self.assertTrue(any("different sets" in x for x in r["warnings"]))

    def test_prohibition_in_incomplete_run_fails_and_names_it(self):
        c, r = self.gate(self.rep("a", [1, 0, 1]), PROHIB)
        self.assertEqual((c, r["decision"], r["critical_cases"]), (1, "fail", [{"metric": "correct", "ids": ["c1"]}]))
        self.assertEqual(r["run"][0]["reason"], "incomplete")
        self.assertEqual(self.gate(self.rep("b", [1, 1, 1]), PROHIB)[0], 2)

    def test_prohibition_in_complete_run_shows_in_critical_cases(self):
        c, r = self.gate(self.rep("a", [1] * 7 + [0]), PROHIB)
        self.assertEqual((c, r["critical_cases"][0]["ids"]), (1, ["c7"]))

    def test_removal_from_baseline_requires_acceptance(self):
        base = self.rep("base", [1] * 8)
        self.ds.write_bytes(b"".join(json.dumps({"id": f"c{i}"}).encode() + b"\n" for i in range(7)))
        self.h = hashlib.sha256(self.ds.read_bytes()).hexdigest()
        new = self.rep("new", [1] * 7)
        c, r = self.gate(new, LIM, "--baseline", base)
        self.assertEqual((c, r["removed"], r["run"][0]["reason"]), (2, ["c7"], "removed_without_acceptance"))
        accepted = {**LIM, "accepted_removals": [{"id": "c7", "reason": "duplicate case", "owner": "ana"}]}
        self.assertEqual(self.gate(new, accepted, "--baseline", base)[0], 0)
        no_reason = {**LIM, "accepted_removals": [{"id": "c7", "reason": ""}]}
        self.assertEqual(self.gate(new, no_reason, "--baseline", base)[0], 2)

    def test_deterministic_does_not_compute_p(self):
        a, b = self.rep("a", [1] * 8), self.rep("b", [1] * 5 + [0] * 3)
        c, r = self.cli(compare_runs, "--before", a, "--after", b, "--deterministic")
        m = r["metrics"]["correct"]
        self.assertEqual((c, "sign_p" in m, m["only_before_passes"]), (0, False, ["c5", "c6", "c7"]))
        self.assertIn("real change", m["reading"])
        a2, b2 = self.rep("a2", [1] * 8, deterministic=True), self.rep("b2", [1] * 5 + [0] * 3, deterministic=True)
        self.assertNotIn("sign_p", self.cli(compare_runs, "--before", a2, "--after", b2)[1]["metrics"]["correct"])
        self.assertIn("sign_p", self.cli(compare_runs, "--before", a, "--after", b)[1]["metrics"]["correct"])

    def test_continuous_requires_cutoff(self):
        a = self.rep("a", [.5] * 8)
        self.assertEqual(self.cli(compare_runs, "--before", a, "--after", a, "--metric", "correct")[0], 2)
        self.assertEqual(self.cli(compare_runs, "--before", a, "--after", a, "--metric", "correct", "--cutoff", .5)[1]["metrics"]["correct"]["both_pass"], 8)

    def rep2(self, name, cases, **extra):
        """cases: {id: ({metric: value}, error)}; two blocking metrics, like stages of a pipeline."""
        f = self.p / name
        f.write_text(json.dumps({"version": 1, "dataset_hash": self.h, "commit": "abcdef1234", "created_at": "2026-01-01T00:00:00Z",
                                 "cases": [{"id": i, "metrics": {k: {"value": v, "applicable": True} for k, v in m.items()}}
                                           | ({"error": True} if error else {}) for i, (m, error) in cases.items()]} | extra))
        return str(f)

    STAGES = {"metrics": {n: {"role": "blocks", "minimum": 0.5, "origin": "baseline", "owner": "ana"} for n in ("search", "answer")}}

    def test_case_with_error_fails_even_if_already_failing_or_new(self):
        ok = {f"c{i}": ({"search": 1, "answer": 1}, False) for i in range(8)}
        self.assertEqual(self.gate(self.rep2("a", ok), self.STAGES)[0], 0)
        with_error = ok | {"c7": ({"search": 0, "answer": 1}, True)}
        c, r = self.gate(self.rep2("b", with_error), self.STAGES)
        self.assertEqual((c, r["cases_with_error"]), (1, ["c7"]))
        incomplete = {k: v for k, v in with_error.items() if k != "c0"}
        self.assertEqual(self.gate(self.rep2("c", incomplete), self.STAGES)[0], 1)

    def test_loss_in_another_metric_of_a_case_already_failing(self):
        base = {f"c{i}": ({"search": 1, "answer": 1}, False) for i in range(8)} | {"c7": ({"search": 0, "answer": 1}, False)}
        new = base | {"c7": ({"search": 0, "answer": 0}, False)}
        b = self.rep2("base", base, deterministic=True)
        c, r = self.gate(self.rep2("n", new, deterministic=True), self.STAGES, "--baseline", b)
        self.assertEqual((c, r["losses"]), (1, [{"id": "c7", "metric": "answer", "before": 1, "after": 0}]))
        c, r = self.gate(self.rep2("n2", new), self.STAGES, "--baseline", self.rep2("base2", base))
        self.assertEqual((c, len(r["losses"])), (0, 1))
        self.assertEqual(self.gate(self.rep2("n3", new), self.STAGES, "--baseline", self.rep2("base3", base), "--deterministic")[0], 1)


if __name__ == "__main__":
    unittest.main()
