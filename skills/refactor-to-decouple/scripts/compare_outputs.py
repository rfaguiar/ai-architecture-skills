#!/usr/bin/env python3
"""Compares the behavior of two versions of a program with the same inputs.

Each command receives ONE JSON input on stdin and writes the result (preferably JSON) to stdout.
Include the effects in the result: what was written, sent or raised. An expected error is behavior too:
the exit code is part of the comparison. Each version runs twice per input; whatever varies is "unstable".

WARNING: runs the given commands, with whatever effects they have. Use test databases and services.
Exit: 0 same; 1 different; 2 invalid input, unstable or timed out; 3 command not found.
"""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


def split(cmd):
    if os.name != "nt":
        return shlex.split(cmd)
    return [p[1:-1] if len(p) > 1 and p[0] == p[-1] and p[0] in "\"'" else p for p in shlex.split(cmd, posix=False)]


def run(cmd, item, timeout):
    r = subprocess.run(cmd, input=json.dumps(item, ensure_ascii=False).encode(), capture_output=True, timeout=timeout)
    text = r.stdout.decode("utf-8", "replace").strip()
    try:
        body = json.loads(text)
    except ValueError:
        body = {"(text)": text.replace("\r\n", "\n")}
    return {"(exit code)": r.returncode, "output": body}


def differences(a, b, ignore, path=""):
    """1 and 1.0, or 1 and true, are different: the comparison is by JSON."""
    if path and (path in ignore or path.rsplit(".", 1)[-1] in ignore):
        return []
    if isinstance(a, dict) and isinstance(b, dict):
        found = []
        for k in sorted(set(a) | set(b)):
            c = f"{path}.{k}" if path else k
            if k not in a or k not in b:
                if c not in ignore and k not in ignore:
                    found.append((c, a.get(k, "(missing)"), b.get(k, "(missing)")))
            else:
                found += differences(a[k], b[k], ignore, c)
        return found
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in differences(p, q, ignore, f"{path}[{i}]")]
    return [] if json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True) else [(path, a, b)]


def short(v):
    t = json.dumps(v, ensure_ascii=False)
    return v if len(t) <= 200 else t[:200] + "…"


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--inputs", type=Path, required=True, help="JSONL, one input per line")
    p.add_argument("--before", required=True)
    p.add_argument("--after", required=True)
    p.add_argument("--ignore", action="append", default=[], metavar="FIELD", help="field name or path; shown in the result")
    p.add_argument("--timeout", type=float, default=30, help="seconds per run")
    a = p.parse_args(argv)
    try:
        inputs = [json.loads(x) for x in a.inputs.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
        if not inputs:
            raise ValueError("no inputs")
        cmds = {"before": split(a.before), "after": split(a.after)}
        if not all(cmds.values()):
            raise ValueError("empty command")
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    for side, c in cmds.items():
        found = shutil.which(c[0])
        if not found:
            print(f"error: --{side} command not found: {c[0]}", file=sys.stderr)
            return 3
        c[0] = found
    ignore, same, different, unstable, errors, failures = set(a.ignore), 0, [], [], [], 0
    for n, item in enumerate(inputs, 1):
        r, stable = {}, True
        try:
            for side, c in cmds.items():
                r[side], other = run(c, item, a.timeout), run(c, item, a.timeout)
                v = differences(r[side], other, ignore)
                if v:
                    stable = False
                    unstable.append({"input": n, "version": side, "fields": [x[0] for x in v]})
        except subprocess.TimeoutExpired:
            errors.append({"input": n, "version": side, "error": "timed out"})
            continue
        except OSError as x:
            errors.append({"input": n, "version": side, "error": type(x).__name__})
            continue
        if not stable:
            continue
        failures += r["before"]["(exit code)"] != 0
        d = differences(r["before"], r["after"], ignore)
        same += not d
        different += [{"input": n, "field": c.removeprefix("output."), "before": short(x), "after": short(y)} for c, x, y in d]
    warnings = []
    if failures == len(inputs):
        warnings.append("The previous version failed on every input: check the command; equality here proves nothing")
    if ignore:
        warnings.append("Some fields are ignored: check that they are not part of the behavior")
    print(json.dumps({"version": 1, "inputs": len(inputs), "same": same, "different": different, "unstable": unstable,
                      "errors": errors, "ignored": sorted(ignore), "before_with_error_code": failures, "warnings": warnings}, ensure_ascii=False, indent=1))
    return 1 if different else 2 if unstable or errors or failures == len(inputs) else 0


if __name__ == "__main__":
    sys.exit(main())
