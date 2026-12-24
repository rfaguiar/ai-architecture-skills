#!/usr/bin/env python3
"""Validates the structure of every skill and eval scenario. Read-only; no model, no network.

python tools/validate_repo.py [--root .]
Exit: 0 clean; 1 with problems (one per line, "path: problem").
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
TEXT_SUFFIXES = {".md", ".py", ".json", ".jsonl", ".yaml", ".yml", ".sh", ".txt", ".go", ".mod", ""}
PLACE = '#!/usr/bin/env bash\nset -eu\ncp -R "$(dirname "$0")/files/." .\n'


def frontmatter(text):
    """Minimal YAML frontmatter reader: top-level keys, with folded (>) and plain values."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end < 0:
        return None
    meta, key = {}, None
    for line in text[4:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            key, value = m[1], m[2].strip()
            meta[key] = "" if value in (">", "|", ">-", "|-") else value
        elif key and line.startswith(" "):
            meta[key] = (meta[key] + " " + line.strip()).strip()
    return meta


def git_modes(root):
    try:
        out = subprocess.run(["git", "ls-files", "-s"], cwd=root, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    return {line.split("\t", 1)[1]: line.split()[0] for line in out.splitlines()}


def check(root):
    P = []
    modes = git_modes(root)
    skills = sorted(p for p in (root / "skills").iterdir() if p.is_dir())
    if not skills:
        P.append("skills/: no skills found")
    for s in skills:
        rel = s.relative_to(root).as_posix()
        md = s / "SKILL.md"
        if not md.is_file():
            P.append(f"{rel}: missing SKILL.md")
            continue
        text = md.read_text(encoding="utf-8")
        meta = frontmatter(text)
        if meta is None:
            P.append(f"{rel}/SKILL.md: missing or malformed frontmatter")
            continue
        if meta.get("name") != s.name:
            P.append(f"{rel}/SKILL.md: name {meta.get('name')!r} does not match the folder")
        if not NAME.match(s.name) or len(s.name) > 64:
            P.append(f"{rel}: folder name must be lowercase words joined by hyphens, at most 64 characters")
        desc = meta.get("description", "")
        if not desc:
            P.append(f"{rel}/SKILL.md: empty description")
        elif len(desc) > 1024:
            P.append(f"{rel}/SKILL.md: description has {len(desc)} characters; the limit is 1024")
        for doc in [md, *s.glob("references/*.md"), *s.glob("assets/*.md")]:
            for target in LINK.findall(doc.read_text(encoding="utf-8")):
                if re.match(r"^[a-z]+:", target):
                    continue
                if not (doc.parent / target).resolve().exists():
                    P.append(f"{doc.relative_to(root).as_posix()}: broken link {target}")
        evals = s / "evals"
        cases = sorted(p for p in evals.iterdir() if p.is_dir()) if evals.is_dir() else []
        if not cases:
            P.append(f"{rel}: no eval scenarios")
        for c in cases:
            P += check_case(root, c, modes)
    for f in sorted(root.rglob("*")):
        parts = f.relative_to(root).parts
        if not f.is_file() or ".git" in parts or "__pycache__" in parts or "node_modules" in parts:
            continue
        if f.suffix in TEXT_SUFFIXES and b"\r\n" in f.read_bytes():
            P.append(f"{f.relative_to(root).as_posix()}: CRLF line endings")
        if "'" in f.name:
            P.append(f"{f.relative_to(root).as_posix()}: apostrophe in the file name")
    return P


def check_case(root, c, modes):
    P, rel = [], c.relative_to(root).as_posix()
    case = c / "case.yaml"
    if not case.is_file():
        return [f"{rel}: missing case.yaml"]
    y = case.read_text(encoding="utf-8")
    if 'schema_version: "1.1"' not in y:
        P.append(f"{rel}/case.yaml: schema_version must be \"1.1\"")
    if not re.search(rf"^name: {re.escape(c.name)}$", y, re.M):
        P.append(f"{rel}/case.yaml: name does not match the folder")
    if "expected_outcome:" not in y:
        P.append(f"{rel}/case.yaml: missing expected_outcome")
    prompt = c / "prompt.md"
    meta = frontmatter(prompt.read_text(encoding="utf-8")) if prompt.is_file() else None
    if meta is None:
        P.append(f"{rel}/prompt.md: missing or without frontmatter")
    else:
        for k in ("max_turns", "timeout_seconds", "allowed_tools"):
            if k not in meta:
                P.append(f"{rel}/prompt.md: missing {k}")
        body = prompt.read_text(encoding="utf-8").split("---", 2)[2]
        m = re.search(r"^Input files: (.+)$", body, re.M)
        files = c / "files"
        if m:
            for name in (x.strip() for x in m[1].split(",")):
                if not (files / name).is_file():
                    P.append(f"{rel}/prompt.md: input file {name} not in files/")
            listed = {x.strip() for x in m[1].split(",")}
            present = {p.relative_to(files).as_posix() for p in files.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
            for extra in sorted(present - listed):
                P.append(f"{rel}/files/{extra}: present but not listed in Input files")
    graders = sorted((c / "graders").glob("*.md")) if (c / "graders").is_dir() else []
    if not graders:
        P.append(f"{rel}: no graders")
    for g in graders:
        gm = frontmatter(g.read_text(encoding="utf-8"))
        if not gm or gm.get("type") != "llm" or "weight" not in gm:
            P.append(f"{g.relative_to(root).as_posix()}: grader needs frontmatter with type llm and weight")
        elif not g.read_text(encoding="utf-8").split("---", 2)[2].strip():
            P.append(f"{g.relative_to(root).as_posix()}: empty criterion")
    if "scaffold_script: place-files.sh" in y:
        place = c / "place-files.sh"
        if not place.is_file() or place.read_text(encoding="utf-8") != PLACE:
            P.append(f"{rel}/place-files.sh: missing or not the standard copy script")
        elif modes and modes.get(f"{rel}/place-files.sh") != "100755":
            P.append(f"{rel}/place-files.sh: not executable in git (git update-index --chmod=+x)")
        if not (c / "files").is_dir():
            P.append(f"{rel}: scaffold script but no files/")
    for report in (c / "files").glob("*.json") if (c / "files").is_dir() else []:
        try:
            d = json.loads(report.read_text(encoding="utf-8"))
        except ValueError:
            P.append(f"{report.relative_to(root).as_posix()}: invalid JSON")
            continue
        ds = c / "files" / "cases.jsonl"
        if isinstance(d, dict) and "dataset_hash" in d and ds.is_file():
            h = hashlib.sha256(ds.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            if d["dataset_hash"] != h:
                P.append(f"{report.relative_to(root).as_posix()}: dataset_hash does not match cases.jsonl")
    return P


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    a = p.parse_args(argv)
    problems = check(a.root.resolve())
    for x in problems:
        print(x)
    print(f"{len(problems)} problems" if problems else "ok", file=sys.stderr)
    return int(bool(problems))


if __name__ == "__main__":
    sys.exit(main())
