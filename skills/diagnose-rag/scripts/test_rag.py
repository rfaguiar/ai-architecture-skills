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
import check_index  # noqa: E402
import stage_positions as pos  # noqa: E402


def st(name, *ids, scores=None, **k):
    return {"name": name, "results": [{"id": i, "score": s} for i, s in zip(ids, scores or [None] * len(ids))]} | k


class Positions(unittest.TestCase):
    def run_stages(self, *stages, order="lower_better", expected=("x",)):
        return pos.analyze({"expected_chunks": list(expected), "order": order, "stages": list(stages)})

    def test_first_loss(self):
        r = self.run_stages(st("retrieval", "a", "x"), st("rerank", "a"), st("context", "a"))
        self.assertEqual((r["first_loss"], r["stages"][0]["positions"]), ("rerank", {"x": 2}))

    def test_empty_is_not_absent(self):
        r = self.run_stages(st("retrieval", filters={"plan": "starter"}))
        self.assertEqual(r["stages"][0]["status"], "empty")
        self.assertIn("filter", r["warnings"][0])

    def test_order(self):
        for order, expected in (("lower_better", True), ("higher_better", False)):
            self.assertIs(self.run_stages(st("r", "x", "a", scores=[.9, .2]), order=order)["stages"][0]["order_contradicts_score"], expected)
        self.assertIsNone(self.run_stages(st("r", "x", scores=[.9]))["stages"][0]["order_contradicts_score"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.run_stages(st("r", "x"), expected=())


class Index(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name)
        (self.p / "f/sub").mkdir(parents=True)
        for n in ("a.md", "b.md", "sub/c.md", "new.md"):
            (self.p / "f" / n).write_bytes(n.encode() + b"\r\nend")

    def h(self, n):
        return hashlib.sha256((self.p / "f" / n).read_bytes()).hexdigest()

    def run_check(self, lines, *extra, manifest=None):
        (self.p / "i.jsonl").write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
        args = ["--sources", str(self.p / "f"), "--index", str(self.p / "i.jsonl"), *extra]
        if manifest is not None:
            (self.p / "m.json").write_text(json.dumps(manifest))
            args += ["--manifest", str(self.p / "m.json")]
        o = io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()):
            c = check_index.main(args)
        return c, json.loads(o.getvalue()) if o.getvalue() else None

    def test_all_classes(self):
        c, r = self.run_check([{"id": "1", "file": "a.md", "hash": self.h("a.md"), "metadata": {"plan": "pro"}},
                               {"id": "1", "file": "a.md", "hash": self.h("a.md"), "metadata": {}},
                               {"id": "2", "file": "b.md", "hash": "old"}, {"id": "3", "file": "sub\\c.md", "metadata": {"hash": self.h("sub/c.md")}},
                               {"id": "4", "file": "deleted.md", "hash": "z"}], manifest={"a.md": self.h("a.md"), "b.md": {"hash": "other"}})
        self.assertEqual((c, r["new"], r["removed"], r["changed"], r["same"], r["duplicate"]),
                         (1, ["new.md"], ["deleted.md"], ["b.md"], ["a.md", "sub/c.md"], ["1"]))
        self.assertEqual(r["manifest_differs_from_index"], ["b.md"])
        self.assertEqual(r["metadata"]["plan"], {"distinct": 1, "missing_in": 4, "values": {"pro": 1}})

    def test_mixed_versions(self):
        _, r = self.run_check([{"id": "1", "file": "a.md", "hash": "v1"}, {"id": "2", "file": "a.md", "hash": "v2"}])
        self.assertEqual(r["mixed_versions"], ["a.md"])

    def test_no_divergence_and_text_rule(self):
        names = ("a.md", "b.md", "sub/c.md", "new.md")
        self.assertEqual(self.run_check([{"id": n, "file": n, "hash": self.h(n)} for n in names])[0], 0)
        lf = [{"id": n, "file": n, "hash": hashlib.sha256(n.encode() + b"\nend").hexdigest()} for n in names]
        c, r = self.run_check(lf)
        self.assertEqual((c, bool(r["warnings"])), (1, True))
        self.assertEqual(self.run_check(lf, "--hash-rule", "text")[0], 0)

    def test_invalid(self):
        self.assertEqual(self.run_check([{"id": "1"}])[0], 2)


if __name__ == "__main__":
    unittest.main()
