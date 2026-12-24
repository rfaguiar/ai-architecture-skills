#!/usr/bin/env python3
"""Compares two runs of the same set, case by case.

Compares only the cases present in both runs; removed and new ones are listed in "removed" and "new".
Exact two-sided sign test over the cases that changed, except in a deterministic evaluation (--deterministic, or
"deterministic": true in both reports): there every change is real and p is not computed.
Prints only IDs, never the content of the cases.
Exit: 0 compared; 2 no case in common or invalid input.
"""
import argparse
import json
import sys
from math import comb

from gate import Undecided, read_report


def sign_p(losses, gains):
    n = losses + gains
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(losses, gains) + 1)) / 2 ** n) if n else 1.0


def compare(A, B, metric, cutoff, field="tags", deterministic=False):
    def point(c):
        m = c["metrics"].get(metric)
        if not m or not m.get("applicable", True):
            return None, "not_applicable"
        if m.get("value") is None:
            return None, "measurement_failure"
        return m["value"] >= cutoff - 1e-9, None

    r = {"only_before_passes": [], "only_after_passes": [], "both_pass": 0, "both_fail": 0, "outside_comparison": {}}
    tags = {}
    for i in sorted(A):
        (x, mx), (y, my) = point(A[i]), point(B[i])
        if mx or my:
            r["outside_comparison"].setdefault(mx or my, []).append(i)
            continue
        if x == y:
            r["both_pass" if x else "both_fail"] += 1
        else:
            r["only_before_passes" if x else "only_after_passes"].append(i)
        marks = B[i].get(field) or A[i].get(field) or ["(no tag)"]
        for e in [marks] if isinstance(marks, str) else marks:
            t = tags.setdefault(e, {"cases": 0, "before": 0, "after": 0, "lost": [], "gained": []})
            t["cases"] += 1
            t["before"] += x
            t["after"] += y
            if x != y:
                t["lost" if x else "gained"].append(i)
    if deterministic:
        r["reading"] = "deterministic evaluation: every case that changed is a real change"
    else:
        r["sign_p"] = round(sign_p(len(r["only_before_passes"]), len(r["only_after_passes"])), 4)
        r["reading"] = "difference larger than chance" if r["sign_p"] <= 0.05 else "cannot be told apart from chance"
    r["by_tag"] = dict(sorted(tags.items(), key=lambda kv: (kv[1]["after"] - kv[1]["before"], kv[0])))
    return r


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--before", required=True)
    p.add_argument("--after", required=True)
    p.add_argument("--metric", action="append", help="default: all; can repeat")
    p.add_argument("--cutoff", type=float, help="required for a continuous metric: value from which the case passes")
    p.add_argument("--tag-field", default="tags", metavar="FIELD")
    p.add_argument("--deterministic", action="store_true", help="the same version always gives the same result: no sign test")
    a = p.parse_args(argv)
    try:
        ra, rb = read_report(a.before), read_report(a.after)
        A, B = ({c["id"]: c for c in r["cases"]} for r in (ra, rb))
        common = set(A) & set(B)
        if not common:
            raise Undecided("no case in common between the runs")
        det = a.deterministic or (ra.get("deterministic") is True and rb.get("deterministic") is True)
        out = {"version": 1, "cases": len(common), "deterministic": det, "removed": sorted(set(A) - common),
               "new": sorted(set(B) - common), "metrics": {}, "warnings": []}
        if out["removed"] or out["new"]:
            out["warnings"].append(f"different sets: only the {len(common)} cases in common were compared; "
                                   f"{len(out['removed'])} removed and {len(out['new'])} new are left out, and the raw mean is not usable")
        if ra.get("dataset_hash") != rb.get("dataset_hash"):
            out["warnings"].append("different dataset_hash: check that the question and expectation of the common cases did not change")
        A, B = ({i: x[i] for i in common} for x in (A, B))
        every = sorted({n for c in [*A.values(), *B.values()] for n in c["metrics"]})
        for m in a.metric or every:
            if m not in every:
                raise Undecided(f"unknown metric: {m}. Available: {', '.join(every)}")
            vals = {x["metrics"][m]["value"] for x in [*A.values(), *B.values()] if m in x["metrics"]} - {None, 0, 1}
            if vals and a.cutoff is None:
                if a.metric:
                    raise Undecided(f"{m} is continuous: pass --cutoff")
                out["warnings"].append(f"{m}: continuous, not compared; pass --metric {m} --cutoff N")
                continue
            out["metrics"][m] = compare(A, B, m, 1.0 if a.cutoff is None else a.cutoff, a.tag_field, det)
        if len(out["metrics"]) > 1 and not det:
            out["warnings"].append("Several metrics compared: one may pass p <= 0.05 by chance")
    except (Undecided, OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
