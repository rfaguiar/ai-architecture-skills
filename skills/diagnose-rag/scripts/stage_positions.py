#!/usr/bin/env python3
"""Shows the position of the expected chunk at each RAG stage and where it disappears.

Input (JSON):
{"question": "...", "expected_chunks": ["id"], "order": "lower_better" | "higher_better",
 "stages": [{"name": "retrieval", "filters": {}, "order": "optional, per stage",
             "results": [{"id": "...", "score": 0.37}]}]}
Exit: 0 analyzed; 2 invalid input. Prints no chunk text.
"""
import argparse
import json
import sys
from pathlib import Path

ORDERS = ("lower_better", "higher_better")


def analyze(d):
    expected = set(d["expected_chunks"])
    if not expected:
        raise ValueError("expected_chunks is empty: say which chunk should answer")
    if not d["stages"]:
        raise ValueError("no stages")
    out, warnings, loss, seen = [], [], None, False
    for s in d["stages"]:
        order = s.get("order", d.get("order"))
        if order is not None and order not in ORDERS:
            raise ValueError(f"{s['name']}: order must be {' or '.join(ORDERS)}")
        ids = [r["id"] for r in s["results"]]
        pos = {i: ids.index(i) + 1 for i in sorted(expected) if i in ids}
        scores = [r["score"] for r in s["results"] if r.get("score") is not None]
        contradicts = None
        if order and len(scores) > 1:
            pairs = list(zip(scores, scores[1:]))
            contradicts = any(a > b for a, b in pairs) if order == "lower_better" else any(a < b for a, b in pairs)
        status = "present" if pos else "empty" if not ids else "absent"
        if loss is None and not pos:
            loss = s["name"]
        elif loss is not None and pos:
            warnings.append(f"{s['name']}: the chunk reappears after the loss; check the order of the stages")
        seen |= bool(pos)
        out.append({"name": s["name"], "status": status, "positions": pos, "total": len(ids), "repeated": len(ids) - len(set(ids)),
                    "filters": s.get("filters") or {}, "order_contradicts_score": contradicts})
        if status == "empty":
            warnings.append(f"{s['name']}: zero results; check that each filter value exists in the index")
        if contradicts:
            warnings.append(f"{s['name']}: results are not ordered from best to worst according to '{order}'")
    if loss and not seen:
        warnings.append("The chunk appears in no stage: check the index and the filters before touching rerank or prompt")
    return {"version": 1, "first_loss": loss, "stages": out, "warnings": warnings,
            "note": "first_loss is where the symptom shows; the cause may be in the filters or in that stage's input"}


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("capture", type=Path)
    a = p.parse_args(argv)
    try:
        r = analyze(json.loads(a.capture.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, AttributeError) as e:
        print(f"error: capture is not in the expected format ({type(e).__name__}: {e})", file=sys.stderr)
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
