#!/usr/bin/env python3
"""Checks exported spans against a telemetry policy. Read-only; never prints the value it found.

Normalized span, one per line (JSONL):
{"trace": "...", "id": "...", "parent": null, "name": "rag.search", "status": "ok|error|unset", "status_message": "",
 "attributes": {}, "events": [{"name": "exception", "attributes": {}}]}
With --format otlp, reads OTLP JSON (a single document or one per line).
Policy: see assets/telemetry.example.json. Markers: one text per line, planted in the synthetic data.
Exit: 0 clean; 1 with violations; 2 invalid input. "review" lists points that may be legitimate and does not fail.
"identity" always lists, without the value, the attributes that identify a customer, user or session, at the root, in
the stages and in the resource, even when allowed. Each one needs a decision in the policy's "identity.allowed";
without it, it is an "identity_without_decision" violation.
"""
import argparse
import fnmatch
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

PATTERNS = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "cpf": re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),  # Brazilian taxpayer ID; add your own document formats here
    "key": re.compile(r"\b(?:sk|pk|rk|ghp|gho|xox[bap]|AKIA|AIza)[-_A-Za-z0-9]{12,}|Bearer\s+[\w.-]{12,}", re.I),
    "url_with_password": re.compile(r"\b[a-z][a-z0-9+]*://[^\s/:@]+:[^\s/@]+@"),
}
DATE = re.compile(r"\b20\d\d-?\d\d-?\d\d\b")
IDENTITY = re.compile(r"^(enduser|user|session)\.|client\.address|tenant|user_?id|username|customer|account", re.I)
ID_IN_NAME = re.compile(r"\d{4,}|[0-9a-f]{8}-[0-9a-f]{4}-|@", re.I)


def otlp_value(v):
    for k, x in (v or {}).items():
        if k == "arrayValue":
            return [otlp_value(i) for i in x.get("values", [])]
        if k == "kvlistValue":
            return {i["key"]: otlp_value(i.get("value")) for i in x.get("values", [])}
        return int(x) if k == "intValue" else x
    return None


def attributes(items):
    return {a["key"]: otlp_value(a.get("value")) for a in items or []}


def from_otlp(docs):
    spans, resources = [], []
    for d in docs:
        for rs in d.get("resourceSpans", []):
            resources.append(attributes(rs.get("resource", {}).get("attributes")))
            for ss in rs.get("scopeSpans", []):
                for s in ss.get("spans", []):
                    st = s.get("status") or {}
                    code = st.get("code", 0)
                    spans.append({"trace": s["traceId"], "id": s["spanId"], "parent": s.get("parentSpanId") or None, "name": s["name"],
                                  "status": "error" if code in (2, "STATUS_CODE_ERROR") else "ok" if code in (1, "STATUS_CODE_OK") else "unset",
                                  "status_message": st.get("message", ""), "attributes": attributes(s.get("attributes")),
                                  "events": [{"name": e.get("name", ""), "attributes": attributes(e.get("attributes"))} for e in s.get("events") or []]})
    return spans, resources


def read_json(p):
    text = p.read_text(encoding="utf-8-sig")
    try:
        d = json.loads(text)
        return d if isinstance(d, list) else [d]
    except ValueError:
        return [json.loads(x) for x in text.splitlines() if x.strip()]


def check(spans, resources, pol, markers):
    allowed, allowed_events = pol["allowed_attributes"], pol.get("allowed_events", [])
    max_chars, required = pol.get("max_chars", 200), pol.get("required", {})
    violations, review, identity = Counter(), Counter(), Counter()
    decided = (pol.get("identity") or {}).get("allowed") if isinstance(pol.get("identity"), dict) else None

    def mask(t):
        for m in markers:
            t = re.sub(re.escape(m), "***", t, flags=re.I)
        for r in PATTERNS.values():
            t = r.sub("***", t)
        t = re.sub(r"[0-9a-f]{8}-[0-9a-f-]{20,}|\d{4,}", "#", t, flags=re.I)
        return t if len(t) <= 80 else t[:80] + "…"

    def flag(target, rule, span, field, severity):
        target[(rule, mask(span), mask(field), severity)] += 1

    def content(span, field, value):
        t = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        for n, m in enumerate(markers, 1):
            if m.casefold() in t.casefold():
                flag(violations, f"marker_{n}", span, field, "high")
        for name, r in PATTERNS.items():
            if r.search(t):
                flag(violations, f"pattern_{name}", span, field, "high")
        if len(t) > max_chars:
            flag(violations, "long_value", span, field, "medium")

    def matches(name, patterns):
        return any(fnmatch.fnmatchcase(name, p) for p in patterns)

    def who(where, k):
        if IDENTITY.search(k):
            identity[(where, k)] += 1
            if not matches(k, decided or []):
                flag(violations, "identity_without_decision", where.split(":", 1)[1], k, "high")

    for r in resources:
        for k, v in r.items():
            content("(resource)", k, v)
            who("resource:(resource)", k)
    traces = defaultdict(list)
    for s in spans:
        traces[s["trace"]].append(s)
        n = s["name"]
        content(n, "(span name)", n)
        if ID_IN_NAME.search(DATE.sub("", n)):
            flag(violations, "name_with_id", n, "(span name)", "medium")
        for k, v in s["attributes"].items():
            content(n, k, v)
            who(f"{'root' if not s.get('parent') else 'stage'}:{n}", k)
            if not matches(k, allowed):
                flag(violations, "attribute_not_allowed", n, k, "medium")
        if s.get("status_message"):
            content(n, "(status message)", s["status_message"])
        exception = False
        for e in s.get("events", []):
            exception |= e["name"] == "exception"
            if e["name"] != "exception" and not matches(e["name"], allowed_events):
                flag(violations, "event_not_allowed", n, e["name"], "medium")
            for k, v in e["attributes"].items():
                if k == "exception.stacktrace":  # long by nature: only its content matters
                    v = v if any(m.casefold() in str(v).casefold() for m in markers) else ""
                content(n, f"{e['name']}/{k}", v)
        if exception and s["status"] != "error":
            flag(violations, "exception_without_error_status", n, "status", "high")
        for pattern, fields in required.items():
            if fnmatch.fnmatchcase(n, pattern) and s["status"] != "error":
                for f in fields:
                    if f not in s["attributes"]:
                        flag(violations, "required_missing", n, f, "medium")
    with_error = 0
    for ss in traces.values():
        ids = {s["id"] for s in ss}
        roots = [s for s in ss if not s.get("parent")]
        for s in ss:
            if s.get("parent") and s["parent"] not in ids:
                flag(violations, "orphan", s["name"], "parent", "medium")
        errors = [s for s in ss if s["status"] == "error"]
        with_error += bool(errors)
        if errors and roots and not any(r["status"] == "error" for r in roots):
            for s in errors:
                flag(review, "error_not_reaching_root", s["name"], "status", "review")
    groups = defaultdict(set)
    for s in spans:
        groups[re.sub(r"\d+", "#", s["name"])].add(s["name"])
    for g, names in groups.items():
        if len(names) > 3:
            flag(violations, "name_with_cardinality", g, f"{len(names)} names", "medium")
    unseen = [p for p in required if not any(fnmatch.fnmatchcase(s["name"], p) for s in spans)]

    def listing(c):
        return [dict(zip(("rule", "span", "field", "severity"), k)) | {"occurrences": v}
                for k, v in sorted(c.items(), key=lambda x: ({"high": 0}.get(x[0][3], 1), x[0]))]
    return {"version": 1, "traces": len(traces), "spans": len(spans), "traces_with_error": with_error,
            "violations": listing(violations), "review": listing(review),
            "identity": [{"where": w.split(":", 1)[0], "span": mask(w.split(":", 1)[1]), "field": k, "decided": matches(k, decided or []),
                          "occurrences": v} for (w, k), v in sorted(identity.items())],
            "coverage": {"spans_seen": dict(sorted(Counter(mask(s["name"]) for s in spans).items())), "stages_not_seen": unseen},
            "warnings": (["Policy stages with no span: path not run or not instrumented"] if unseen else [])
            + (["No trace with an error: provoke failures before concluding"] if not with_error else [])
            + (["Policy without 'identity': decide, with a reason, which customer and user identification may go into traces"]
               if decided is None else [])
            + ([] if markers else ["No markers: free-text leaks only show up by pattern or length"])}


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--spans", type=Path, required=True)
    p.add_argument("--policy", type=Path, required=True)
    p.add_argument("--markers", type=Path)
    p.add_argument("--format", choices=["normalized", "otlp"], default="normalized")
    a = p.parse_args(argv)
    try:
        pol = json.loads(a.policy.read_text(encoding="utf-8-sig"))
        marks = [x.strip() for x in a.markers.read_text(encoding="utf-8-sig").splitlines() if x.strip()] if a.markers else []
        docs = read_json(a.spans)
        spans, resources = from_otlp(docs) if a.format == "otlp" else (docs, [])
        if not spans:
            raise ValueError("no spans; check --format")
        r = check(spans, resources, pol, marks)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, AttributeError) as e:
        print(f"error: spans or policy out of format ({type(e).__name__}: {e})", file=sys.stderr)
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return int(bool(r["violations"]))


if __name__ == "__main__":
    sys.exit(main())
