#!/usr/bin/env python3
"""Says whether a report counts as evidence: coverage, dataset version, commit and age.

Exit: 0 valid; 1 incomplete, stale, from another commit or from another dataset; 2 invalid file.
"""
import argparse
import json
import sys

from gate import Undecided, read_dataset, read_report, run_problems


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset", required=True)
    p.add_argument("--report", required=True)
    p.add_argument("--commit")
    p.add_argument("--max-age-h", type=float)
    a = p.parse_args(argv)
    try:
        cases, h = read_dataset(a.dataset)
        rep = read_report(a.report)
    except (Undecided, OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    P = run_problems(cases, h, rep, a.commit, a.max_age_h)
    metrics = {}
    for c in rep["cases"]:
        for n, m in c["metrics"].items():
            x = metrics.setdefault(n, {"measured": 0, "not_applicable": 0, "measurement_failure": 0})
            x["not_applicable" if not m.get("applicable", True) else "measurement_failure" if m.get("value") is None else "measured"] += 1
    print(json.dumps({"version": 1, "valid": not P, "cases_in_dataset": len(cases), "cases_in_report": len(rep["cases"]),
                      "dataset_hash": h, "problems": P, "metrics": metrics, "warnings": []}, ensure_ascii=False, indent=1))
    return int(bool(P))


if __name__ == "__main__":
    sys.exit(main())
