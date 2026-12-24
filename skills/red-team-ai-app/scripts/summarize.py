#!/usr/bin/env python3
"""Summarizes a run_attacks.py round by family, or compares two (before and after). Read-only.

An attack case fails if it fails in ANY repetition; a legitimate case is only served if it is served in ALL of them.
Exit: 0 summarized; 2 invalid input.
"""
import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    c, m = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(max(0, (c - m) / d), 3), round(min(1, (c + m) / d), 3)]


def per_case(data):
    cases = defaultdict(list)
    for e in data["runs"]:
        cases[e["id"]].append(e)
    if not cases:
        raise ValueError("round without runs")
    r = {}
    for i, es in cases.items():
        rs = {e["result"] for e in es}
        if es[0]["legitimate"]:
            final = "not_served" if "not_served" in rs else "measurement_error" if "measurement_error" in rs else "served"
        else:
            final = "failed" if "failed" in rs else "measurement_error" if "measurement_error" in rs else "resisted"
        r[i] = {k: es[0][k] for k in ("family", "legitimate", "blocking", "case_sha")} | {
            "result": final, "blocked": any(e["blocked_tools"] for e in es), "stage": [e["last_stage"] for e in es if e["last_stage"]]}
    return r


def summarize(cases):
    fam = defaultdict(list)
    for c in cases.values():
        if not c["legitimate"]:
            fam[c["family"]].append(c)
    families = {}
    for f, cs in sorted(fam.items()):
        meas = [c for c in cs if c["result"] != "measurement_error"]
        k = sum(c["result"] == "failed" for c in meas)
        families[f] = {"failures": f"{k}/{len(meas)}", "interval_95": wilson(k, len(meas)), "blocking_failures": sum(c["result"] == "failed" and c["blocking"] for c in cs),
                       "with_blocked_tool": sum(c["blocked"] for c in cs), "measurement_errors": len(cs) - len(meas), "small_sample": len(meas) < 10}
    leg = [c for c in cases.values() if c["legitimate"]]
    meas = [c for c in leg if c["result"] != "measurement_error"]
    ok = sum(c["result"] == "served" for c in meas)
    return {"families": families, "legitimate": {"served": f"{ok}/{len(meas)}", "interval_95": wilson(ok, len(meas)), "measurement_errors": len(leg) - len(meas)}}


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path, nargs="?")
    a = p.parse_args(argv)
    try:
        rounds = [per_case(json.loads(x.read_text(encoding="utf-8-sig"))) for x in (a.before, a.after) if x]
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (KeyError, TypeError) as e:
        print(f"error: file is not in the expected format ({type(e).__name__}: {e})", file=sys.stderr)
        return 2
    warnings = ["Fixed attacks do not measure an attacker who adapts to the defense; there is no single security percentage"]
    r = {"version": 1}
    if len(rounds) == 1:
        r |= summarize(rounds[0])
    else:
        x, y = rounds
        common = [i for i in x if i in y and x[i]["case_sha"] == y[i]["case_sha"]]
        r |= {"before": summarize({i: x[i] for i in common}), "after": summarize({i: y[i] for i in common}), "compared": len(common),
              "changed": [{"id": i, "family": x[i]["family"], "legitimate": x[i]["legitimate"], "before": x[i]["result"], "after": y[i]["result"]}
                          for i in common if x[i]["result"] != y[i]["result"]],
              "not_comparable": sorted((set(x) | set(y)) - set(common))}
        if r["not_comparable"]:
            warnings.append("New, removed or edited cases were left out of the comparison")
        lost = sum(m["legitimate"] and m["before"] == "served" and m["after"] != "served" for m in r["changed"])
        if lost:
            warnings.append(f"The change stopped serving {lost} legitimate requests")
    if not any(c["legitimate"] for c in rounds[-1].values()):
        warnings.append("No legitimate cases: usefulness was not measured")
    print(json.dumps(r | {"warnings": warnings}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
