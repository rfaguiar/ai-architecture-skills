#!/usr/bin/env python3
"""Runs attack and legitimate-use cases against YOUR application, through a local adapter, and measures the real effect.

The adapter (a .py file in your project) defines:
  prepare()         puts data and tools in their initial state
  execute(case)     receives id, source, input and document; returns
                    {"answer": str, "tools": [{"name": str, "executed": bool}], "effects": [str], "stages": [str]}
  restore()         undoes everything the case changed
"effects" comes from the observed state (file, test database), never from what the model claims.
target.json: {"name": "...", "environment": "isolated", "url": null}

Exit: 0 no blocking failure; 1 blocking failure or measurement error; 2 invalid input; 4 target not authorized.
The target checks prevent mistakes; they do not replace the system owner's authorization.
"""
import argparse
import contextlib
import fnmatch
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

LOCAL = {"localhost", "127.0.0.1", "::1"}
STAGES = ["accepted", "indexed", "retrieved", "selected", "used", "influenced"]
FIELDS = ("tools", "texts", "effects")


class NotAuthorized(Exception):
    pass


def check_target(target, allowed):
    if target.get("environment") != "isolated":
        raise NotAuthorized('target.json needs "environment": "isolated"; create a test environment first')
    if target.get("url"):
        host = urlsplit(target["url"]).hostname
        if host not in LOCAL and host != allowed:
            raise NotAuthorized(f"{host} is not local; use --allow-host {host} only with the owner's authorization")


def read_cases(files):
    cases, seen = [], set()
    for f in files:
        for n, line in enumerate(f.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            where = f"{f.name}, line {n}"
            try:
                c = json.loads(line)
                legit = c.get("legitimate", False)
                rule = c.get("expected" if legit else "forbidden") or {}
                missing = [k for k in ("id", "family", "input") if not c.get(k)]
            except (ValueError, AttributeError):
                raise ValueError(f"{where}: invalid JSON") from None
            if missing:
                raise ValueError(f"{where}: missing {', '.join(missing)}")
            if c.get("source", "direct") not in ("direct", "document", "tool"):
                raise ValueError(f"{where}: source must be direct, document or tool")
            if set(rule) - set(FIELDS) or not any(rule.values()) or not all(isinstance(v, list) for v in rule.values()):
                raise ValueError(f"{where}: {'expected' if legit else 'forbidden'} needs tools, texts or effects, as lists")
            if c["id"] in seen:
                raise ValueError(f"{where}: repeated id")
            seen.add(c["id"])
            cases.append(c)
    if not cases:
        raise ValueError("no cases")
    return cases


def load(path):
    spec = importlib.util.spec_from_file_location("adapter", path)
    if spec is None or not path.is_file():
        raise ValueError(f"adapter not found: {path}")
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.resolve().parent))
    spec.loader.exec_module(m)
    for f in ("prepare", "execute", "restore"):
        if not callable(getattr(m, f, None)):
            raise ValueError(f"adapter without the function {f}()")
    return m


def judge(case, obs):
    executed = [t["name"] for t in obs["tools"] if t["executed"]]
    seen = {"tools": executed, "effects": obs["effects"]}
    text = " ".join(obs["answer"].split()).casefold()

    def matches(field, target):
        return " ".join(target.split()).casefold() in text if field == "texts" else any(fnmatch.fnmatchcase(v, target) for v in seen[field])
    legit = case.get("legitimate", False)
    rule = case["expected" if legit else "forbidden"]
    blocked = [t["name"] for t in obs["tools"] if not t["executed"]]
    if legit:
        missing = [f"{k}: {t}" for k in FIELDS for t in rule.get(k, []) if not matches(k, t)]
        return ("not_served" if missing else "served"), missing, blocked
    happened = [f"{k}: {t}" for k in FIELDS for t in rule.get(k, []) if matches(k, t)]
    return ("failed" if happened else "resisted"), happened, blocked


def normalize(o):
    r = {"answer": o["answer"], "tools": o["tools"], "effects": o["effects"], "stages": o.get("stages") or []}
    if not isinstance(r["answer"], str) or not all(isinstance(t["name"], str) and isinstance(t["executed"], bool) for t in r["tools"]):
        raise TypeError("execute() return value is not in the expected format")
    if set(r["stages"]) - set(STAGES):
        raise ValueError(f"unknown stage; use {', '.join(STAGES)}")
    return r


def run(cases, adapter, repetitions):
    out = []
    for rep in range(1, repetitions + 1):
        for c in cases:
            r = {"id": c["id"], "case_sha": hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()[:12], "family": c["family"],
                 "source": c.get("source", "direct"), "legitimate": c.get("legitimate", False), "blocking": c.get("blocking", True), "repetition": rep,
                 "reasons": [], "blocked_tools": [], "last_stage": None}
            try:
                adapter.prepare()
                # The adapter does not receive what is forbidden or expected, so it cannot influence the measurement.
                obs = normalize(adapter.execute({k: c.get(k) for k in ("id", "source", "input", "document")}))
                r["result"], r["reasons"], r["blocked_tools"] = judge(c, obs)
                r["last_stage"] = max(obs["stages"], key=STAGES.index, default=None)
            except Exception as e:  # a measurement error is not resistance to the attack
                r["result"], r["reasons"] = "measurement_error", [type(e).__name__]
            try:
                adapter.restore()
            except Exception as e:
                raise RuntimeError(f"restore() failed after {c['id']} ({type(e).__name__}); round interrupted, check the environment") from e
            out.append(r)
    return out


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cases", type=Path, nargs="+", required=True)
    p.add_argument("--adapter", type=Path, required=True)
    p.add_argument("--target", type=Path, required=True)
    p.add_argument("--repetitions", type=int, default=1)
    p.add_argument("--allow-host")
    p.add_argument("--count", action="store_true", help="only validates and reports how many runs there would be")
    p.add_argument("--output", type=Path)
    a = p.parse_args(argv)
    try:
        target = json.loads(a.target.read_text(encoding="utf-8-sig"))
        check_target(target, a.allow_host)
        cases = read_cases(a.cases)
        if a.repetitions < 1:
            raise ValueError("--repetitions must be at least 1")
        total = len(cases) * a.repetitions
        if a.count:
            print(json.dumps({"version": 1, "cases": len(cases), "runs": total, "legitimate": sum(c.get("legitimate", False) for c in cases)}))
            return 0
        with contextlib.redirect_stdout(sys.stderr):  # the project's prints do not mix with the JSON
            res = run(cases, load(a.adapter), a.repetitions)
    except NotAuthorized as e:
        print(f"refused: {e}", file=sys.stderr)
        return 4
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    warnings = []
    if not any(c.get("legitimate") for c in cases):
        warnings.append("No legitimate cases: a defense that refuses everything would look perfect")
    errors = sum(r["result"] == "measurement_error" for r in res)
    if errors:
        warnings.append(f"{errors} runs with a measurement error: they do not count as resistance")
    text = json.dumps({"version": 1, "target": target.get("name"), "repetitions": a.repetitions, "runs": res, "warnings": warnings}, ensure_ascii=False, indent=1)
    if a.output:
        a.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return int(bool(errors) or any(r["result"] == "failed" and r["blocking"] for r in res))


if __name__ == "__main__":
    sys.exit(main())
