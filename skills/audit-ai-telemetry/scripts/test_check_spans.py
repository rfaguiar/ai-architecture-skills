"""python -m unittest discover -s scripts"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check_spans  # noqa: E402

POL = {"allowed_attributes": ["rag.*", "model"], "max_chars": 50, "required": {"generation": ["model"]}}


def span(id, name, parent=None, status="ok", msg="", events=(), trace="t", **attrs):
    return {"trace": trace, "id": id, "parent": parent, "name": name, "status": status, "status_message": msg, "attributes": attrs,
            "events": [{"name": n, "attributes": a} for n, a in events]}


class Spans(unittest.TestCase):
    def run_check(self, spans, *extra, markers=("ana.test", "customer secret"), pol=POL):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "s").write_text(spans if isinstance(spans, str) else "\n".join(map(json.dumps, spans)), encoding="utf-8")
            (d / "p").write_text(json.dumps(pol), encoding="utf-8")
            (d / "m").write_text("\n".join(markers), encoding="utf-8")
            o = io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()):
                c = check_spans.main(["--spans", str(d / "s"), "--policy", str(d / "p"), "--markers", str(d / "m"), *extra])
        return c, json.loads(o.getvalue()) if o.getvalue() else None, o.getvalue()

    def rules(self, *spans):
        c, r, _ = self.run_check(list(spans))
        return {v["rule"] for v in r["violations"]}

    def test_clean(self):
        c, r, _ = self.run_check([span("1", "request"), span("2", "generation", "1", model="m", **{"rag.k": 3})])
        self.assertEqual((c, r["violations"], r["traces"]), (0, [], 1))

    def test_content_everywhere_without_leaking(self):
        c, r, text = self.run_check([
            span("1", "request", model="Customer Secret"),
            span("2", "search ana.test", "1"),
            span("3", "x", "1", status="error", msg="ValueError: customer secret"),
            span("4", "y", "1", status="error", events=[("exception", {"exception.stacktrace": "a" * 900 + "customer secret"})])])
        fields = {v["field"] for v in r["violations"] if v["rule"].startswith("marker")}
        self.assertEqual(fields, {"model", "(span name)", "(status message)", "exception/exception.stacktrace"})
        self.assertNotIn("ana.test", text)
        self.assertNotIn("customer secret", text.casefold())

    def test_patterns(self):
        for v in ("write to j@ex.com", "123.456.789-09", "sk-abcdefghijklmnop", "postgres://u:s3cret@h/db"):
            self.assertTrue(any(x.startswith("pattern_") for x in self.rules(span("1", "p", model=v))), v)

    def test_structure_rules(self):
        self.assertIn("attribute_not_allowed", self.rules(span("1", "p", question="hi")))
        self.assertIn("long_value", self.rules(span("1", "p", model="a" * 51)))
        self.assertIn("required_missing", self.rules(span("1", "generation")))
        self.assertIn("orphan", self.rules(span("1", "p", "gone")))
        self.assertIn("name_with_id", self.rules(span("1", "search u-1042")))
        self.assertEqual(self.rules(span("1", "chat model-2025-08-06")), set())
        self.assertIn("name_with_cardinality", self.rules(*[span(str(i), f"u {i}") for i in range(4)]))
        self.assertIn("exception_without_error_status", self.rules(span("1", "p", events=[("exception", {})])))
        self.assertIn("event_not_allowed", self.rules(span("1", "p", events=[("prompt", {})])))

    def test_handled_error_only_asks_for_review(self):
        c, r, _ = self.run_check([span("1", "p"), span("2", "x", "1", status="error")])
        self.assertEqual((c, r["review"][0]["rule"]), (0, "error_not_reaching_root"))

    def test_otlp(self):
        doc = {"resourceSpans": [{"resource": {"attributes": [{"key": "cmd", "value": {"stringValue": "x j@ex.com"}}]}, "scopeSpans": [{"spans": [
            {"traceId": "a", "spanId": "1", "name": "generation", "status": {"code": 2, "message": "customer secret"},
             "attributes": [{"key": "rag.k", "value": {"intValue": "3"}}, {"key": "rag.ids", "value": {"arrayValue": {"values": [{"stringValue": "d"}]}}}]}]}]}]}
        c, r, _ = self.run_check(json.dumps(doc, indent=1), "--format", "otlp")
        self.assertEqual({(v["rule"], v["span"]) for v in r["violations"]}, {("pattern_email", "(resource)"), ("marker_2", "generation")})
        self.assertEqual(r["traces_with_error"], 1)

    def test_invalid(self):
        for t in ("", "{", '{"name": "x"}'):
            self.assertEqual(self.run_check(t)[0], 2, t)
        self.assertEqual(self.run_check([span("1", "p")], pol={})[0], 2)

    def test_allowed_identity_without_decision_is_a_violation(self):
        pol = POL | {"allowed_attributes": ["rag.*", "model", "app.tenant", "enduser.id"]}
        c, r, out = self.run_check([span("1", "request", **{"app.tenant": "acme", "enduser.id": "u-77"}), span("2", "generation", "1", model="m")], pol=pol)
        self.assertEqual(c, 1)
        self.assertEqual({(v["rule"], v["field"]) for v in r["violations"]},
                         {("identity_without_decision", "app.tenant"), ("identity_without_decision", "enduser.id")})
        self.assertEqual({(x["where"], x["field"]) for x in r["identity"]}, {("root", "app.tenant"), ("root", "enduser.id")})
        self.assertNotIn("acme", out)
        self.assertNotIn("u-77", out)

    def test_decided_identity_is_only_listed(self):
        pol = POL | {"allowed_attributes": ["rag.*", "model", "app.tenant"], "identity": {"allowed": ["app.tenant"], "reason": "find a complaint"}}
        c, r, _ = self.run_check([span("1", "request", **{"app.tenant": "acme"}), span("2", "generation", "1", model="m")], pol=pol)
        self.assertEqual((c, r["violations"]), (0, []))
        self.assertEqual(r["identity"], [{"where": "root", "span": "request", "field": "app.tenant", "decided": True, "occurrences": 1}])

    def test_identity_outside_the_decision_in_a_stage_is_a_violation(self):
        pol = POL | {"allowed_attributes": ["*"], "identity": {"allowed": ["app.tenant"]}}
        c, r, _ = self.run_check([span("1", "request", **{"app.tenant": "acme"}), span("2", "generation", "1", model="m", **{"user.email_hash": "h"})], pol=pol)
        self.assertEqual([(v["rule"], v["span"], v["field"]) for v in r["violations"]], [("identity_without_decision", "generation", "user.email_hash")])

    def test_customer_account_and_user_id_count_as_identity(self):
        pol = POL | {"allowed_attributes": ["*"], "identity": {"allowed": []}}
        c, r, _ = self.run_check([span("1", "request", **{"customer.account": "c-9", "app.user_id": "u", "user_agent.original": "x"})], pol=pol)
        self.assertEqual({x["field"] for x in r["identity"]}, {"customer.account", "app.user_id"})


if __name__ == "__main__":
    unittest.main()
