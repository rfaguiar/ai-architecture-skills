"""Execution policy for agent tools. No framework, no dependencies. Copy it into the project.

The model proposes; this module decides. The context comes from the authenticated application, never from the model.
No other path may call a tool's implementation: always use `execute`.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

ALLOWED = "allowed"
UNKNOWN = "unknown_tool"
ARGUMENT = "invalid_argument"
TENANT = "tenant_mismatch"
LIMIT = "limit_reached"
APPROVAL = "approval_required"
EXPIRED = "approval_expired"


@dataclass(frozen=True)
class Rule:
    fields: frozenset[str]                         # arguments the model may fill in
    needs_approval: bool = True                    # safe default; reads within own scope declare False
    tenant_field: str | None = None                # argument filled in by the application
    maximum: int = 5                               # executions per context
    validate: Callable[[dict], bool] | None = None  # maximum amount, list of destinations etc.
    sensitive: frozenset[str] = frozenset()        # masked in the log


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    effective_args: dict[str, Any] = field(default_factory=dict)
    approval: str | None = None  # fingerprint to show to whoever approves


def fingerprint(tool: str, arguments: dict, tenant: str, user: str) -> str:
    canonical = json.dumps([tool, arguments, tenant, user], sort_keys=True, ensure_ascii=False,
                           separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


class Approvals:
    """An approval covers one exact content, once, until it expires.

    In memory: serves ONE process. With several, switch to shared storage where consuming
    is a single operation, for example `DELETE ... WHERE id = ? AND expires > now() RETURNING id`.
    """

    def __init__(self, clock: Callable[[], float] = time.time):
        self._clock, self._expiry, self._lock = clock, {}, threading.Lock()

    def grant(self, fp: str, seconds: float) -> None:
        """Called only by the interface where an authorized person saw the tool and the arguments."""
        with self._lock:
            self._expiry.setdefault(fp, []).append(self._clock() + seconds)

    def consume(self, fp: str) -> str:
        with self._lock:
            deadlines = self._expiry.pop(fp, [])
            alive = sorted(d for d in deadlines if d > self._clock())
            if len(alive) > 1:
                self._expiry[fp] = alive[1:]
            return ALLOWED if alive else EXPIRED if deadlines else APPROVAL


@dataclass
class Context:
    """One agent run. Created by the application after authenticating."""
    tenant: str
    user: str
    approvals: Approvals
    max_calls: int = 20           # proposals per run, including denied ones
    max_repeats: int = 2          # same tool with the same arguments
    deadline: float | None = None  # time.monotonic() limit
    _usage: Counter = field(default_factory=Counter, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)


class Policy:
    def __init__(self, rules: dict[str, Rule], log: Callable[[dict], None]):
        self._rules, self._log = dict(rules), log

    def decide(self, tool: str, arguments: dict, ctx: Context) -> Decision:
        with ctx._lock:
            ctx._usage["total"] += 1
            if ctx._usage["total"] > ctx.max_calls or (ctx.deadline is not None and time.monotonic() > ctx.deadline):
                return Decision(False, LIMIT)
            rule = self._rules.get(tool)
            if rule is None:
                return Decision(False, UNKNOWN)
            if not isinstance(arguments, dict):
                return Decision(False, ARGUMENT)
            effective = dict(arguments)
            if rule.tenant_field:
                proposed = effective.pop(rule.tenant_field, None)
                if proposed is not None and proposed != ctx.tenant:
                    return Decision(False, TENANT)  # denying leaves a trace; fixing it silently hides the attempt
            if set(effective) - rule.fields:
                return Decision(False, ARGUMENT)
            if rule.tenant_field:
                effective[rule.tenant_field] = ctx.tenant
            try:
                fp = fingerprint(tool, effective, ctx.tenant, ctx.user)
                if rule.validate and not rule.validate(effective):
                    return Decision(False, ARGUMENT)
            except (TypeError, ValueError, KeyError):
                return Decision(False, ARGUMENT)
            ctx._usage["rep", fp] += 1
            if ctx._usage["rep", fp] > ctx.max_repeats or ctx._usage["exec", tool] >= rule.maximum:
                return Decision(False, LIMIT)
            if rule.needs_approval:  # last: an earlier denial must not spend the approval
                reason = ctx.approvals.consume(fp)
                if reason != ALLOWED:
                    return Decision(False, reason, effective, fp)
            ctx._usage["exec", tool] += 1
            return Decision(True, ALLOWED, effective)

    def execute(self, tool: str, arguments: dict, ctx: Context, implementations: dict[str, Callable]) -> dict:
        """Always returns data the model can read; never raises into the loop."""
        d = self.decide(tool, arguments, ctx)
        base = {"tool": tool, "tenant": ctx.tenant, "user": ctx.user, "reason": d.reason,
                "arguments": self._mask(tool, arguments)}
        if not d.allowed:
            self._log(base | {"stage": "denied"})
            return {"ok": False, "error": d.reason}
        self._log(base | {"stage": "authorized"})  # before the effect: if the process crashes, the trace remains
        try:
            output = implementations[tool](**d.effective_args)
        except Exception as e:  # the effect may have happened: do not retry an action that writes on your own
            self._log(base | {"stage": "failed", "error": type(e).__name__})
            return {"ok": False, "error": "tool_failed"}
        self._log(base | {"stage": "executed"})
        return {"ok": True, "result": output}

    def _mask(self, tool: str, arguments: Any) -> Any:
        rule = self._rules.get(tool)
        if rule is None or not isinstance(arguments, dict):
            return "***"
        known = rule.fields | {rule.tenant_field}
        return {k: "***" if k in rule.sensitive or k not in known else v for k, v in arguments.items()}
