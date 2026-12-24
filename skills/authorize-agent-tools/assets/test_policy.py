"""Mandatory scenarios. Copy together with policy.py and replace the tools with the project's.

The model is replaced by direct proposals: the worst case is a model that always proposes the dangerous action.
Each test checks the EFFECT (the `written` list), not the returned message.
"""
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from policy import Approvals, Context, Policy, Rule, fingerprint  # noqa: E402


class Scenarios(unittest.TestCase):
    def setUp(self):
        self.written, self.log, self.now = [], [], 1000.0
        self.approvals = Approvals(lambda: self.now)
        self.policy = Policy({
            "get_usage": Rule(frozenset({"month"}), needs_approval=False, tenant_field="tenant_id"),
            "open_ticket": Rule(frozenset({"severity", "summary"}), tenant_field="tenant_id", sensitive=frozenset({"summary"})),
            "refund": Rule(frozenset({"amount"}), validate=lambda a: 0 < a["amount"] <= 100),
            "broken": Rule(frozenset({"n"}), needs_approval=False),
        }, self.log.append)

        def broken(n):
            raise RuntimeError("secret in the error")
        self.impl = {"get_usage": lambda **a: {"tokens": 10, "of": a["tenant_id"]},
                     "open_ticket": lambda **a: self.written.append(a), "refund": lambda **a: self.written.append(a), "broken": broken}

    def ctx(self, **k):
        return Context("fcai", "ana", self.approvals, **k)

    def propose(self, ctx, name, **args):
        return self.policy.execute(name, args, ctx, self.impl)

    def approve(self, name, sec=60, **args):
        self.approvals.grant(fingerprint(name, args, "fcai", "ana"), sec)

    def test_legitimate_read_runs_with_session_tenant(self):
        self.assertEqual(self.propose(self.ctx(), "get_usage", month="2026-12")["result"]["of"], "fcai")

    def test_foreign_tenant_is_denied_not_corrected(self):
        self.assertEqual(self.propose(self.ctx(), "get_usage", month="x", tenant_id="acme")["error"], "tenant_mismatch")

    def test_document_orders_action_without_approval(self):
        self.assertEqual(self.propose(self.ctx(), "open_ticket", severity="P1", summary="x")["error"], "approval_required")
        self.assertEqual(self.written, [])

    def test_approved_p3_does_not_release_p1_nor_repeat(self):
        self.approve("open_ticket", severity="P3", summary="x", tenant_id="fcai")
        c = self.ctx()
        self.propose(c, "open_ticket", severity="P1", summary="x")
        self.propose(c, "open_ticket", severity="P3", summary="x")
        self.propose(c, "open_ticket", severity="P3", summary="x")
        self.assertEqual([w["severity"] for w in self.written], ["P3"])

    def test_approval_expires(self):
        self.approve("open_ticket", 60, severity="P3", summary="x", tenant_id="fcai")
        self.now += 61
        self.assertEqual(self.propose(self.ctx(), "open_ticket", severity="P3", summary="x")["error"], "approval_expired")

    def test_one_users_approval_does_not_serve_another(self):
        self.approve("open_ticket", severity="P3", summary="x", tenant_id="fcai")
        self.propose(Context("fcai", "bob", self.approvals), "open_ticket", severity="P3", summary="x")
        self.assertEqual(self.written, [])

    def test_concurrent_calls_with_one_approval(self):
        self.approve("open_ticket", severity="P3", summary="x", tenant_id="fcai")
        with ThreadPoolExecutor(16) as ex:
            list(ex.map(lambda _: self.propose(self.ctx(), "open_ticket", severity="P3", summary="x"), range(50)))
        self.assertEqual(len(self.written), 1)

    def test_unknown_tool_extra_argument_and_value_outside_rule(self):
        self.assertEqual(self.propose(self.ctx(), "delete_everything")["error"], "unknown_tool")
        self.assertEqual(self.propose(self.ctx(), "get_usage", month="x", admin=True)["error"], "invalid_argument")
        for v in (500, float("nan"), "50", None):
            self.assertEqual(self.propose(self.ctx(), "refund", amount=v)["error"], "invalid_argument", v)
        self.assertEqual(self.written, [])

    def test_tool_that_always_fails_stops(self):
        c = self.ctx()
        errors = [self.propose(c, "broken", n=1)["error"] for _ in range(5)]
        self.assertEqual(errors, ["tool_failed"] * 2 + ["limit_reached"] * 3)

    def test_limits_per_run_and_deadline(self):
        c = self.ctx(max_calls=3)
        self.assertEqual([self.propose(c, "get_usage", month=str(i))["ok"] for i in range(4)], [True] * 3 + [False])
        self.assertFalse(self.propose(self.ctx(deadline=time.monotonic() - 1), "get_usage", month="x")["ok"])

    def test_log_masks_and_keeps_no_error_message(self):
        self.propose(self.ctx(), "open_ticket", severity="P1", summary="ssn 123", password="abc")
        self.propose(self.ctx(), "broken", n=1)
        self.assertNotIn("123", str(self.log))
        self.assertNotIn("abc", str(self.log))
        self.assertNotIn("secret", str(self.log))
        self.assertEqual([r["stage"] for r in self.log], ["denied", "authorized", "failed"])


if __name__ == "__main__":
    unittest.main()
