"""Used in CI: python evaluation/gate.py results.json"""
import json
import sys

MINIMUM = 0.8


def passed(results):
    scores = [r["score"] for r in results if r.get("score") is not None]
    return sum(scores) / len(scores) >= MINIMUM


if __name__ == "__main__":
    sys.exit(0 if passed(json.load(open(sys.argv[1], encoding="utf-8"))) else 1)
