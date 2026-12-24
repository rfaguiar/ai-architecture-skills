"""python -m unittest discover -s scripts"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import calibrate  # noqa: E402


def pairs(pos, neg):
    return [{"id": f"{r}{i}", "reuse": r == "p", "similarity": s} for r, g in (("p", pos), ("n", neg)) for i, s in enumerate(g)]


SEPARABLE = pairs([.90 + i / 400 for i in range(20)], [.40 + i / 100 for i in range(20)])
MIXED = pairs([.60 + i / 60 for i in range(20)], [.61 + i / 60 for i in range(20)])


class Calibrate(unittest.TestCase):
    def run_cli(self, data, *extra):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.jsonl"
            f.write_text(data if isinstance(data, str) else "\n".join(map(json.dumps, data)), encoding="utf-8")
            o, e = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
                c = calibrate.main([str(f), *extra])
        return c, json.loads(o.getvalue()) if o.getvalue() else e.getvalue()

    def test_separable(self):
        c, r = self.run_cli(SEPARABLE)
        self.assertEqual((c, r["verdict"], r["failing_pairs"]), (0, "threshold", []))
        self.assertTrue(.59 < r["threshold"] < .91)
        self.assertGreater(r["holdout"]["wrongful_95_interval"][1], .2)  # 0 of 8 does not prove zero

    def test_distance(self):
        d = [p | {"similarity": 1 - p["similarity"]} for p in SEPARABLE]
        c, r = self.run_cli(d, "--order", "lower_better")
        self.assertEqual(c, 0)
        self.assertTrue(.09 < r["threshold"] < .41)
        self.assertEqual(self.run_cli(d)[1]["verdict"], "not_separable")

    def test_not_separable(self):
        c, r = self.run_cli(MIXED)
        self.assertEqual((c, r["verdict"], r["threshold"]), (1, "not_separable", None))
        self.assertGreater(len(r["failing_pairs"]), 1)

    def test_one_hit_is_not_enough(self):
        c, r = self.run_cli(pairs([.99] + [.5 + i / 100 for i in range(19)], [.7 + i / 100 for i in range(20)]))
        self.assertEqual((c, r["verdict"]), (1, "not_separable"))

    def test_few_or_one_label(self):
        for d in (pairs([.9] * 5, [.1] * 5), pairs([.9] * 40, [])):
            c, r = self.run_cli(d)
            self.assertEqual((c, r["verdict"], r["threshold"]), (1, "insufficient_sample", None))
            self.assertTrue(r["table"])

    def test_repeatable(self):
        self.assertEqual(self.run_cli(MIXED), self.run_cli(MIXED[::-1]))

    def test_invalid(self):
        for d in ("", "{", '{"id":1,"similarity":0.5}', '{"id":1,"reuse":true}', '{"id":1,"reuse":true,"similarity":NaN}'):
            c, e = self.run_cli(d)
            self.assertEqual(c, 2, d)
        self.assertIn("no pairs", self.run_cli("")[1])


if __name__ == "__main__":
    unittest.main()
