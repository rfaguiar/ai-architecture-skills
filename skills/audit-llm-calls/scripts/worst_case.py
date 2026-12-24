#!/usr/bin/env python3
"""Computes the worst case of calls and time for each operation that uses a model.

Input (JSON), layers from outermost to innermost:
{"operations": [{"name": "summarize", "client_timeout_s": 30, "fallbacks": 1,
  "layers": [{"name": "app", "attempts": 3, "timeout_s": null, "timeout_per": "layer", "total_wait_s": 2},
             {"name": "sdk", "attempts": 3, "timeout_s": 10, "timeout_per": "attempt"}]}]}

"attempts" includes the first one: max_retries=2 in an SDK means 3 attempts.
"timeout_per": "attempt" bounds each attempt; "layer" bounds their sum.
"fallbacks" on the operation: the whole chain repeats for each backup. If the fallback lives inside a layer (gateway),
put "fallbacks" on that layer: after its attempts, each backup is called once through the inner layers.
Use null for what was not verified: the result comes out null, not zero.
Exit: 0 no excess; 1 some operation exceeds the client's timeout; 2 invalid input.
"""
import argparse
import json
import sys
from pathlib import Path


def number(v, where, integer=False, minimum=0):
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int if integer else (int, float)) or v < minimum:
        raise ValueError(f"{where}: expected {'integer ' if integer else ''}number >= {minimum} or null")
    return v


def compute(op):
    name = op["name"]
    if not op["layers"]:
        raise ValueError(f"{name}: no layers")
    unknown, warnings, calls, t = [], [], 1, None
    for c in reversed(op["layers"]):
        where = f"{name}/{c['name']}"
        n = number(c.get("attempts"), f"{where}/attempts", True, 1)
        limit = number(c.get("timeout_s"), f"{where}/timeout_s")
        wait = number(c.get("total_wait_s"), f"{where}/total_wait_s")
        per = c.get("timeout_per", "attempt")
        backups = number(c.get("fallbacks", 0), f"{where}/fallbacks", True)
        if backups is None:
            unknown.append(f"{c['name']}.fallbacks")
        if per not in ("attempt", "layer"):
            raise ValueError(f"{where}: timeout_per must be attempt or layer")
        if n is None:
            unknown.append(f"{c['name']}.attempts")
        if limit is None:
            unknown.append(f"{c['name']}.timeout_s")
        if wait is None and n != 1:
            warnings.append(f"{c['name']}: wait between attempts not given; time computed without it")
        times = None if None in (n, backups) else n + backups
        calls = None if None in (calls, times) else calls * times
        if per == "attempt" and limit is not None:
            t = limit if t is None else min(t, limit)
        t = None if None in (t, times) else t * times + (wait or 0)
        if per == "layer" and limit is not None:
            t = limit if t is None else min(t, limit)
    f = number(op.get("fallbacks", 0 if any("fallbacks" in c for c in op["layers"]) else None), f"{name}/fallbacks", True)
    if f is None:
        unknown.append("fallbacks")
    calls = None if None in (calls, f) else calls * (1 + f)
    t = None if None in (t, f) else round(t * (1 + f), 3)
    client = number(op.get("client_timeout_s"), f"{name}/client_timeout_s")
    if client is None:
        unknown.append("client_timeout_s")
    return {"name": name, "max_calls": calls, "max_time_s": t, "client_timeout_s": client,
            "exceeds_client": None if None in (t, client) else t > client,
            "retrying_layers": [c["name"] for c in op["layers"] if (c.get("attempts") or 1) > 1],
            "unknown": unknown, "warnings": warnings}


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("map", type=Path)
    a = p.parse_args(argv)
    try:
        ops = json.loads(a.map.read_text(encoding="utf-8-sig"))["operations"]
        if not ops:
            raise ValueError("no operations")
        r = [compute(o) for o in ops]
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, AttributeError) as e:
        print(f"error: map is not in the expected format ({type(e).__name__}: {e})", file=sys.stderr)
        return 2
    print(json.dumps({"version": 1, "operations": r, "warnings": ["Upper bound: check which layer holds the fallback and what each layer considers retryable"]},
                     ensure_ascii=False, indent=1))
    return int(any(o["exceeds_client"] for o in r))


if __name__ == "__main__":
    sys.exit(main())
