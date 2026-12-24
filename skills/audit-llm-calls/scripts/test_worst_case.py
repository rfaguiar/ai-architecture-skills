"""python -m unittest discover -s scripts"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import worst_case  # noqa: E402


def layer(name, n, t=None, per="attempt", wait=0):
    return {"name": name, "attempts": n, "timeout_s": t, "timeout_per": per, "total_wait_s": wait}


def op(*layers, fallbacks=0, client=30):
    return {"name": "x", "client_timeout_s": client, "fallbacks": fallbacks, "layers": list(layers)}


class WorstCase(unittest.TestCase):
    def c(self, *a, **k):
        r = worst_case.compute(op(*a, **k))
        return r["max_calls"], r["max_time_s"], r["exceeds_client"]

    def test_three_layers(self):
        three = (layer("app", 3), layer("gateway", 3), layer("sdk", 3, 10))
        self.assertEqual(self.c(*three), (27, 270, True))
        self.assertEqual(self.c(*three, fallbacks=1), (54, 540, True))

    def test_fallback_inside_the_gateway(self):
        o = op(layer("app", 3), layer("gateway", 3) | {"fallbacks": 1}, layer("sdk", 3, 10))
        del o["fallbacks"]
        r = worst_case.compute(o)
        self.assertEqual((r["max_calls"], r["max_time_s"], sorted(r["unknown"])), (36, 360, ["app.timeout_s", "gateway.timeout_s"]))

    def test_layer_timeout_cuts_the_sum(self):
        self.assertEqual(self.c(layer("app", 2, 25, "layer"), layer("sdk", 3, 10)), (6, 25, False))
        self.assertEqual(self.c(layer("app", 2, 15, wait=1), layer("sdk", 3, 10)), (6, 31, True))

    def test_unknown_becomes_null(self):
        self.assertEqual(self.c(layer("sdk", None, 10)), (None, None, None))
        self.assertEqual(self.c(layer("sdk", 3)), (3, None, None))
        self.assertEqual(self.c(layer("app", 1, 20, "layer"), layer("sdk", None)), (None, 20, False))
        self.assertEqual(self.c(layer("sdk", 1, 5), fallbacks=None)[0], None)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "m.json"
            for text, expected in ((json.dumps({"operations": [op(layer("sdk", 1, 5))]}), 0), (json.dumps({"operations": [op(layer("sdk", 9, 5))]}), 1),
                                   ("", 2), ('{"operations": []}', 2), ("[]", 2), (json.dumps({"operations": [op(layer("sdk", 0, 5))]}), 2)):
                f.write_text(text, encoding="utf-8")
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(worst_case.main([str(f)]), expected, text)


if __name__ == "__main__":
    unittest.main()
