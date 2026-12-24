#!/usr/bin/env python3
"""Compares two JSON outputs of measure.py. Read-only.

Exit: 0 compared; 1 the --fail-if condition occurred; 2 invalid input or incomparable measurements.
"""
import argparse
import json
import sys
from pathlib import Path


def load(p):
    r = json.loads(Path(p).read_text(encoding="utf-8-sig"))
    if r.get("version") != 1 or "modules" not in r:
        raise ValueError(f"{p}: not a measure.py output, version 1")
    return r


def compare(before, after):
    for field in ("language", "granularity", "with_tests"):
        if before.get(field) != after.get(field):
            raise ValueError(f"incomparable measurements: {field} differs")
    B, A = ({m["id"]: m for m in r["modules"]} for r in (before, after))
    fields = ("ca", "ce", "i", "a", "d", "priority")
    r = {"version": 1, "improved": [], "worsened": [], "same": [], "changed_without_priority_effect": [], "new": [], "removed": sorted(set(B) - set(A)), "warnings": []}
    for k in sorted(A):
        if k not in B:
            r["new"].append(k)
            continue
        x, y = ({f: m[f] for f in fields} for m in (B[k], A[k]))
        diff = y["priority"] - x["priority"]
        if abs(diff) >= 0.01:
            r["improved" if diff < 0 else "worsened"].append({"id": k, "before": x, "after": y})
        elif x != y:
            r["changed_without_priority_effect"].append({"id": k, "before": x, "after": y})
        else:
            r["same"].append(k)
    old, new = ([set(c["modules"]) for c in m["cycles"]] for m in (before, after))
    r["new_cycles"] = [sorted(c) for c in new if not any(c <= o for o in old)]
    r["resolved_cycles"] = [sorted(c) for c in old if not any(c & n for n in new)]
    r["cycles_before"], r["cycles_after"] = len(old), len(new)
    if r["new"] and r["removed"]:
        r["warnings"].append("Renamed modules show up as removed and new")
    return r


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("before")
    p.add_argument("after")
    p.add_argument("--fail-if", choices=["new-cycle"])
    a = p.parse_args(argv)
    try:
        r = compare(load(a.before), load(a.after))
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return int(a.fail_if == "new-cycle" and bool(r["new_cycles"]))


if __name__ == "__main__":
    sys.exit(main())
