#!/usr/bin/env python3
"""Quality gate for evals. Standalone: copy this file into the project and call it in CI.

python gate.py --limits gate.json --report report.json --dataset cases.jsonl [--baseline base.json]
Exit: 0 pass; 1 fail; 2 cannot decide (incomplete run or invalid configuration).
A prohibition (a metric that blocks with minimum 1.0) violated in any case present fails the gate, even with an
incomplete run: the block beats the indecision. The critical cases come out in "critical_cases" before any mean.
A case with "error": true (the system did not answer: exception, timeout) always fails, also as a new case or a case
that was already failing, and also with an incomplete run.
With --baseline, a case that was in the baseline and disappeared only passes if it is in "accepted_removals" of
gate.json, with a reason; "losses" lists each case and blocking metric that dropped. In a deterministic evaluation
(--deterministic, or "deterministic": true in both reports), every loss is real and fails, even with the mean above
the minimum.
"""
import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path


class Undecided(Exception):
    pass


def read_dataset(p):
    raw = Path(p).read_bytes()
    cases = {}
    for n, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            c = json.loads(line)
            ident = c["id"]
        except (ValueError, KeyError, TypeError):
            raise Undecided(f"dataset, line {n}: invalid JSON or no id") from None
        if ident in cases:
            raise Undecided(f"dataset, line {n}: repeated id {ident}")
        cases[ident] = c
    if not cases:
        raise Undecided("empty dataset")
    # normalized line endings: Git may swap LF for CRLF between machines
    return cases, hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def read_report(p):
    r = json.loads(Path(p).read_text(encoding="utf-8-sig"))
    if not isinstance(r, dict) or r.get("version") != 1 or not isinstance(r.get("cases"), list):
        raise Undecided("report out of format, version 1")
    seen = set()
    for c in r["cases"]:
        if not isinstance(c, dict) or "id" not in c or not isinstance(c.get("metrics"), dict):
            raise Undecided("case without id or without metrics")
        if c["id"] in seen:
            raise Undecided(f"repeated id in the report: {c['id']}")
        seen.add(c["id"])
        for name, m in c["metrics"].items():
            v = m.get("value") if isinstance(m, dict) else "?"
            if v is not None and (isinstance(v, str) or not 0 <= v <= 1):
                raise Undecided(f"case {c['id']}, metric {name}: value must be between 0 and 1 or null")
    return r


def run_problems(cases, dataset_hash, rep, commit=None, max_age_h=None, now=None):
    """List of reasons that make the run invalid as evidence."""
    P, present = [], {c["id"] for c in rep["cases"]}
    missing, extra = sorted(set(cases) - present), sorted(present - set(cases))
    if missing:
        P.append({"reason": "incomplete", "detail": f"{len(cases) - len(missing)} of {len(cases)} cases", "ids": missing[:50]})
    if extra:
        P.append({"reason": "cases_outside_dataset", "detail": f"{len(extra)} cases", "ids": extra[:50]})
    if rep.get("dataset_hash") != dataset_hash:
        P.append({"reason": "different_dataset", "detail": "dataset_hash missing or from another version of the dataset"})
    if commit and not (str(rep.get("commit") or "").startswith(commit) or (rep.get("commit") and commit.startswith(rep["commit"]) and len(rep["commit"]) >= 7)):
        P.append({"reason": "different_commit", "detail": f"report evaluated {rep.get('commit')}"})
    if max_age_h is not None:
        try:
            q = dt.datetime.fromisoformat(rep["created_at"])
            q = q if q.tzinfo else q.replace(tzinfo=dt.timezone.utc)
            hours = ((now or dt.datetime.now(dt.timezone.utc)) - q).total_seconds() / 3600
            if hours > max_age_h:
                P.append({"reason": "stale", "detail": f"{hours:.0f} h; maximum {max_age_h} h"})
        except (KeyError, ValueError, TypeError):
            P.append({"reason": "no_date", "detail": "created_at missing or invalid"})
    return P


def check_limits(lim):
    L = lim.get("metrics") if isinstance(lim, dict) else None
    if not L:
        raise Undecided("limits without 'metrics'")
    for name, x in L.items():
        if x.get("role") not in ("blocks", "warns"):
            raise Undecided(f"{name}: role must be blocks or warns")
        if isinstance(x.get("minimum"), bool) or not isinstance(x.get("minimum"), (int, float)) or not 0 <= x["minimum"] <= 1:
            raise Undecided(f"{name}: minimum between 0 and 1")
        for field in ("origin", "owner"):
            if not str(x.get(field) or "").strip() or str(x[field]).startswith("FILL IN"):
                raise Undecided(f"{name}: limit without {field}")
    if not any(x["role"] == "blocks" for x in L.values()):
        raise Undecided("no metric blocks: this gate would never fail")
    return L


def prohibitions(limits):
    return [n for n, x in limits.items() if x["role"] == "blocks" and x["minimum"] >= 1 - 1e-9]


def critical_cases(limits, rep):
    """Violated prohibitions, by metric, with the IDs. Holds for any run, complete or not."""
    out = []
    for name in prohibitions(limits):
        ids = [c["id"] for c in rep["cases"] if name in c["metrics"] and c["metrics"][name].get("applicable", True)
               and c["metrics"][name].get("value") is not None and c["metrics"][name]["value"] < 1 - 1e-9]
        if ids:
            out.append({"metric": name, "ids": ids[:50]})
    return out


def removed(lim, rep, base):
    """Baseline cases missing from the report. Those without an accepted reason make the run invalid."""
    accepted = {x.get("id"): x for x in lim.get("accepted_removals") or [] if isinstance(x, dict)}
    present = {c["id"] for c in rep["cases"]}
    gone = sorted({c["id"] for c in base["cases"]} - present)
    not_accepted = [i for i in gone if not str((accepted.get(i) or {}).get("reason") or "").strip()]
    new = sorted(present - {c["id"] for c in base["cases"]})
    return gone, not_accepted, new


def cases_with_error(rep):
    return [c["id"] for c in rep["cases"] if c.get("error")]


def losses(limits, rep, base):
    """Each case and blocking metric that dropped against the baseline, even if the case already failed another metric."""
    before = {c["id"]: c["metrics"] for c in base["cases"]}
    out = []
    for c in rep["cases"]:
        for name, x in limits.items():
            a, d = (before.get(c["id"]) or {}).get(name), c["metrics"].get(name)
            if x["role"] != "blocks" or not isinstance(a, dict) or not isinstance(d, dict):
                continue
            va, vd = a.get("value"), d.get("value")
            if va is not None and a.get("applicable", True) and (vd is None or not d.get("applicable", True) or vd < va - 1e-9):
                out.append({"id": c["id"], "metric": name, "before": va, "after": vd if d.get("applicable", True) else "not_applicable"})
    return out


def evaluate(limits, rep):
    out, fail = [], False
    for name, x in limits.items():
        measures = [(c["id"], c["metrics"][name]) for c in rep["cases"] if name in c["metrics"]]
        applic = [(i, m) for i, m in measures if m.get("applicable", True)]
        failed = [i for i, m in applic if m.get("value") is None]
        vals = [(i, float(m["value"])) for i, m in applic if m.get("value") is not None]
        mean = sum(v for _, v in vals) / len(vals) if vals else None
        blocks = x["role"] == "blocks"
        if blocks and not applic:
            raise Undecided(f"{name}: blocks, but no case in the report measures it")
        ok = mean is not None and mean + 1e-9 >= x["minimum"] and not failed
        fail |= blocks and not ok
        out.append({"metric": name, "role": x["role"], "mean": None if mean is None else round(mean, 4), "minimum": x["minimum"],
                    "cases_measured": len(vals), "not_applicable": len(measures) - len(applic), "without_the_metric": len(rep["cases"]) - len(measures),
                    "measurement_failure": failed, "below_1": [i for i, v in vals if v < 1][:50], "ok": ok})
    return out, fail


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--limits", required=True)
    p.add_argument("--report", required=True)
    p.add_argument("--dataset", required=True)
    p.add_argument("--commit", help="requires the report to have evaluated this commit")
    p.add_argument("--max-age-h", type=float)
    p.add_argument("--baseline", help="approved report; lists removed, new and per-case losses")
    p.add_argument("--deterministic", action="store_true", help="evaluation without noise: every loss fails")
    a = p.parse_args(argv)
    r = {"version": 1, "decision": "undecided", "critical_cases": [], "cases_with_error": [], "metrics": [], "run": [],
         "warnings": []}
    losses_fail = False
    try:
        lim = json.loads(Path(a.limits).read_text(encoding="utf-8-sig"))
        L = check_limits(lim)
        cases, h = read_dataset(a.dataset)
        rep = read_report(a.report)
        r["run"] = run_problems(cases, h, rep, a.commit, a.max_age_h)
        r["critical_cases"] = critical_cases(L, rep)
        r["cases_with_error"] = cases_with_error(rep)
        if a.baseline:
            base = read_report(a.baseline)
            gone, not_accepted, new = removed(lim, rep, base)
            r["removed"], r["new"], r["losses"] = gone, new, losses(L, rep, base)
            det = a.deterministic or (rep.get("deterministic") is True and base.get("deterministic") is True)
            losses_fail = det and bool(r["losses"])
            if r["losses"] and not det:
                r["warnings"].append("per-case losses listed; without a deterministic evaluation, the decision rests on the means")
            if not_accepted:
                r["run"].append({"reason": "removed_without_acceptance", "detail": f"{len(not_accepted)} baseline cases disappeared",
                                 "ids": not_accepted[:50]})
        today = dt.date.today().isoformat()
        r["warnings"] += [f"{n}: limit review expired on {x['review_by']}" for n, x in L.items() if x.get("review_by") and x["review_by"] < today]
        measured = {n for c in rep["cases"] for n in c["metrics"]}
        r["warnings"] += [f"{n}: measured without a limit" for n in sorted(measured - set(L))]
        if r["run"] and (r["critical_cases"] or r["cases_with_error"]):
            r["decision"], r["reason"] = "fail", "prohibition violated or case with error; the run is also invalid"
            print("fail: " + "; ".join([f"{x['metric']}: {', '.join(x['ids'])}" for x in r["critical_cases"]]
                                       + ([f"error: {', '.join(r['cases_with_error'][:50])}"] if r["cases_with_error"] else [])), file=sys.stderr)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return 1
        if r["run"]:
            raise Undecided("invalid run: " + "; ".join(f"{x['reason']} ({x['detail']})" for x in r["run"]))
        r["metrics"], fail = evaluate(L, rep)
        fail = fail or bool(r["cases_with_error"]) or losses_fail
        r["decision"] = "fail" if fail else "pass"
        code = int(fail)
    except (Undecided, OSError, ValueError, TypeError, AttributeError) as e:
        print(f"undecided: {e}", file=sys.stderr)
        r["reason"], code = str(e), 2
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
