#!/usr/bin/env python3
"""Looks for a semantic cache threshold in labeled pairs; may conclude that none works.

Input (JSONL): {"id": "1", "old": "...", "new": "...", "reuse": true, "similarity": 0.87}
The cutoff is chosen on 60% of the pairs and checked on the other 40% (stratified split, fixed seed).
Error rate = wrongful reuses / pairs that should not be reused.
Exit: 0 threshold found; 1 not separable or insufficient sample; 2 invalid input.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

MINIMUM = 30


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    c, m = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(max(0, (c - m) / d), 3), round(min(1, (c + m) / d), 3)]


def read(path):
    pairs, seen = [], set()
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            p = json.loads(line)
        except ValueError:
            raise ValueError(f"line {n}: invalid JSON") from None
        if not isinstance(p, dict) or "id" not in p:
            raise ValueError(f"line {n}: missing id")
        if not isinstance(p.get("reuse"), bool):
            raise ValueError(f"line {n}: reuse must be true or false")
        s = p.get("similarity")
        if isinstance(s, bool) or not isinstance(s, (int, float)) or not math.isfinite(s):
            raise ValueError(f"line {n}: similarity must be a number")
        if p["id"] in seen:
            raise ValueError(f"line {n}: repeated id")
        seen.add(p["id"])
        pairs.append(p)
    if not pairs:
        raise ValueError("no pairs")
    return pairs


def count(pairs, cutoff):
    pos = [p for p in pairs if p["reuse"]]
    neg = [p for p in pairs if not p["reuse"]]
    return sum(p["_s"] >= cutoff for p in pos), len(pos), sum(p["_s"] >= cutoff for p in neg), len(neg)


def cutoffs(pairs):
    """Midpoint between neighboring scores: does not depend on the exact value of one pair."""
    scores = sorted({p["_s"] for p in pairs}, reverse=True)
    return [(a + b) / 2 for a, b in zip(scores, scores[1:])] + [scores[-1]]


def calibrate(pairs, max_error, min_correct, sign, seed):
    for p in pairs:
        p["_s"] = p["similarity"] * sign
    choice, holdout = [], []
    rng = random.Random(seed)
    for label in (True, False):
        g = sorted((p for p in pairs if p["reuse"] is label), key=lambda p: str(p["id"]))
        rng.shuffle(g)
        k = round(len(g) * .6)
        choice += g[:k]
        holdout += g[k:]
    table = []
    for c in cutoffs(pairs):
        a, na, e, ne = count(pairs, c)
        table.append({"threshold": round(c * sign, 4), "correct": f"{a}/{na}", "wrongful": f"{e}/{ne}"})
    neg = sorted((p for p in pairs if not p["reuse"]), key=lambda p: -p["_s"])
    r = {"version": 1, "pairs": len(pairs), "verdict": None, "threshold": None, "holdout": None, "failing_pairs": [], "table": table, "warnings": []}
    few = len(pairs) < MINIMUM or len({p["reuse"] for p in pairs}) < 2
    best = None
    if choice and holdout and len({p["reuse"] for p in pairs}) == 2:
        for c in cutoffs(choice):
            a, na, e, ne = count(choice, c)
            if na and ne and e / ne <= max_error and a / na >= min_correct and (best is None or a > best[1]):
                best = (c, a)
    reason = "no cutoff respects the maximum error with enough correct reuses"
    if best:
        c = best[0]
        a, na, e, ne = count(holdout, c)
        r["holdout"] = {"tested_threshold": round(c * sign, 4), "correct": f"{a}/{na}", "wrongful": f"{e}/{ne}", "wrongful_95_interval": wilson(e, ne)}
        if not na or not ne:
            few = True
        elif e / ne > max_error or a / na < min_correct:
            reason, best = "the chosen cutoff did not hold on the holdout pairs", None
    if few:
        r["verdict"] = "insufficient_sample"
        r["warnings"].append(f"At least {MINIMUM} pairs are needed, with both labels; the table is exploratory only")
    elif best:
        r["verdict"], r["threshold"] = "threshold", round(best[0] * sign, 4)
        r["failing_pairs"] = [p["id"] for p in neg if p["_s"] >= best[0]]
        r["warnings"].append("Valid for this embedding model and this traffic; recalibrate if either changes")
    else:
        r["verdict"], r["reason"] = "not_separable", reason
    if not best or few:
        pos = sorted((p for p in pairs if p["reuse"]), key=lambda p: p["_s"])
        if neg and pos:
            r["failing_pairs"] = [p["id"] for p in neg if p["_s"] >= pos[0]["_s"]][:10]
            r["correct_above_worst_error"] = f"{sum(p['_s'] > neg[0]['_s'] for p in pos)}/{len(pos)}"
    return r


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pairs", type=Path)
    p.add_argument("--max-error", type=float, default=0.0, help="maximum wrongful reuse rate (a product owner's decision)")
    p.add_argument("--min-correct", type=float, default=0.3, help="minimum fraction of correct reuses for the threshold to be worth it")
    p.add_argument("--order", choices=["higher_better", "lower_better"], default="higher_better", help="lower_better if the score is a distance")
    p.add_argument("--seed", type=int, default=7)
    a = p.parse_args(argv)
    try:
        if not (0 <= a.max_error < 1 and 0 < a.min_correct <= 1):
            raise ValueError("--max-error ranges from 0 to less than 1; --min-correct, from more than 0 to 1")
        r = calibrate(read(a.pairs), a.max_error, a.min_correct, 1 if a.order == "higher_better" else -1, a.seed)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(r | {"max_error": a.max_error, "min_correct": a.min_correct}, ensure_ascii=False, indent=1))
    return 0 if r["verdict"] == "threshold" else 1


if __name__ == "__main__":
    sys.exit(main())
