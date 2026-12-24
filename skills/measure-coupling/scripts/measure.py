#!/usr/bin/env python3
"""Measures coupling between Python or TypeScript/JavaScript modules.

Only reads files: does not import or run the analyzed code.
Exit: 0 success, 2 invalid input, 3 missing dependency (git, with --ref).
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import io
import json
import os
import posixpath
import re
import subprocess
import sys
import tarfile
import tempfile
from collections import defaultdict, deque
from pathlib import Path

VERSION = 1
IGNORED_DIRS = {"node_modules", ".git", ".venv", "venv", "__pycache__", ".next", ".nuxt", ".tox", ".mypy_cache",
                ".pytest_cache", "site-packages", ".turbo"}
BUILD_OUTPUT = {"dist", "build", "out", "coverage", "vendor"}  # only next to a manifest: src/build may be code
MANIFESTS = {"package.json", "pyproject.toml", "setup.py", "setup.cfg", "composer.json", ".git"}
EXT = {"python": (".py",),
       "ts": (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte")}
TEST = re.compile(r"(^|/)(tests?|__tests__|__mocks__|e2e)/|(^|/)(test_[^/]*|[^/]*_test|conftest)\.py$"
                  r"|\.(test|spec|stories)\.[cm]?[jt]sx?$", re.I)


class BadInput(Exception):
    pass


class Missing(Exception):
    pass


# ---------------------------------------------------------------- files
def walk(root: Path):
    for folder, subs, names in os.walk(root):
        manifest = MANIFESTS & {*subs, *names}
        subs[:] = sorted(s for s in subs if s not in IGNORED_DIRS and not (manifest and s in BUILD_OUTPUT)
                         and not (Path(folder) / s / "pyvenv.cfg").exists())
        yield folder, subs, names


def list_files(root: Path, language: str, exclude: list[str], with_tests: bool):
    found, ignored = [], []
    for folder, subs, names in walk(root):
        for name in sorted(names):
            if not name.endswith(EXT[language]):
                continue
            rel = (Path(folder) / name).relative_to(root).as_posix()
            if name.endswith((".d.ts", ".min.js")):
                ignored.append({"file": rel, "reason": "declaration or minified"})
            elif any(fnmatch.fnmatch(rel, g) for g in exclude):
                ignored.append({"file": rel, "reason": "excluded by option"})
            elif not with_tests and TEST.search(rel):
                ignored.append({"file": rel, "reason": "test"})
            else:
                found.append(rel)
    return found, ignored


def count_files(root: Path) -> dict[str, int]:
    n = {k: 0 for k in EXT}
    for folder, subs, names in walk(root):
        for k, exts in EXT.items():
            n[k] += sum(x.endswith(exts) for x in names)
    if not any(n.values()):
        raise BadInput(f"no Python, TypeScript or JavaScript files in {root}")
    return n


# ---------------------------------------------------------------- Python
def python_names(root: Path, files: list[str]) -> dict[str, list[str]]:
    """Dotted name -> files. Accepts any folder that is not a package as an import root."""
    prefix, p = [], root
    while (p / "__init__.py").exists():
        prefix.insert(0, p.name)
        p = p.parent
    packages = {posixpath.dirname(f) for f in files if f.endswith("__init__.py")}
    names = defaultdict(list)
    for f in files:
        parts = f[:-3].split("/")
        if parts[-1] == "__init__":
            parts.pop()
        for i in range(len(f.split("/"))):
            parent = "/".join(f.split("/")[:i])
            if i and parent in packages:
                continue  # nobody imports from inside a package
            name = ".".join((prefix if i == 0 else []) + parts[i:])
            if name:
                names[name].append(f)
        if prefix:
            names[".".join(parts)].append(f)
    return names


def nearest(origin: str, candidates: list[str]) -> str:
    def common(c):
        return len(os.path.commonprefix([origin.split("/"), c.split("/")]))
    return max(candidates, key=lambda c: (common(c), -c.count("/"), c))


def extract_python(root: Path, files: list[str]):
    names = python_names(root, files)
    exists = set(files)
    deps, types, ignored, warnings = {}, {}, [], []

    def resolve(origin, name):
        if name.split(".")[0] in sys.stdlib_module_names and name not in names:
            return None
        cand = names.get(name)
        if not cand:
            return None
        target = nearest(origin, cand)
        if name in sys.stdlib_module_names and posixpath.dirname(target) != posixpath.dirname(origin):
            return None  # import logging is the standard library, not app/logging.py
        return target

    for f in files:
        try:
            tree = ast.parse((root / f).read_bytes(), filename=f)
        except (SyntaxError, ValueError) as e:
            ignored.append({"file": f, "reason": f"invalid syntax: {type(e).__name__}"})
            continue
        targets, runtime = set(), set()
        type_only = {id(x) for node in ast.walk(tree) if isinstance(node, ast.If)
                     and "TYPE_CHECKING" in (getattr(node.test, "id", ""), getattr(node.test, "attr", ""))
                     for child in node.body for x in ast.walk(child)}
        for node in ast.walk(tree):
            before = targets
            targets = set()
            if isinstance(node, ast.Import):
                for al in node.names:
                    parts = al.name.split(".")
                    for i in range(len(parts), 0, -1):
                        r = resolve(f, ".".join(parts[:i]))
                        if r:
                            targets.add(r)
                            break
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    base = f.split("/")[:-1]
                    if node.level - 1 > len(base):
                        targets = before
                        continue
                    base = base[:len(base) - (node.level - 1)] + (node.module.split(".") if node.module else [])
                    c = "/".join(base)

                    def find(x):
                        x = x.lstrip("/")
                        return next((k for k in (x + ".py", posixpath.join(x, "__init__.py")) if k in exists), None)
                    for al in node.names:
                        r = find(f"{c}/{al.name}") or find(c)
                        if r:
                            targets.add(r)
                else:
                    for al in node.names:
                        r = resolve(f, f"{node.module}.{al.name}") or resolve(f, node.module)
                        if r:
                            targets.add(r)
            if id(node) not in type_only:
                runtime |= targets
            targets = before | targets
        deps[f] = {x: x in runtime for x in targets if x != f}
        total = abstract = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                total += 1
                bases = [b.value if isinstance(b, ast.Subscript) else b for b in node.bases]
                bases += [k.value for k in node.keywords if k.arg == "metaclass"]
                labels = {b.id if isinstance(b, ast.Name) else getattr(b, "attr", "") for b in bases}
                abstract += bool(labels & {"Protocol", "ABC", "ABCMeta"})
        types[f] = (abstract, total)
    return deps, types, ignored, warnings


# ---------------------------------------------------------------- TypeScript / JavaScript
TOKENS = re.compile(r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|//[^\n]*|/\*.*?\*/""", re.S)
IMPORTS = [re.compile(r"""\b(?:import|export)\b(?!\s+type\s+(?!from\b)[\w{*])[^;'"`]*?\bfrom\s*['"]([^'"\n]+)['"]"""),
           re.compile(r"""\bimport\s*['"]([^'"\n]+)['"]"""),
           re.compile(r"""\b(?:require|import)\s*\(\s*['"]([^'"\n]+)['"]\s*\)""")]
TYPE_ONLY = re.compile(r"""\b(?:import|export)\s+type\s+(?!from\b)[^;'"`]*?\bfrom\s*['"]([^'"\n]+)['"]""")
EXT_TS = EXT["ts"]


def strip_comments(t: str) -> str:
    return TOKENS.sub(lambda m: m[1] or " ", t)


def read_jsonc(p: Path):
    t = strip_comments(p.read_text(encoding="utf-8-sig", errors="replace"))
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", t))


def extract_ts(root: Path, files: list[str]):
    exists, warnings, ignored = set(files), [], []
    aliases, packages = [], {}
    cand = [p / n for p in (root, *list(root.parents)[:4]) for n in ("tsconfig.json", "jsconfig.json")]
    for folder, subs, names in walk(root):
        if Path(folder) != root:
            cand += [Path(folder) / n for n in ("tsconfig.json", "jsconfig.json") if n in names]
        if "package.json" in names:
            try:
                name = json.loads((Path(folder) / "package.json").read_text(encoding="utf-8-sig")).get("name")
                if name:
                    packages[name] = Path(folder).relative_to(root).as_posix()
            except (ValueError, AttributeError):
                pass
    for c in cand:
        if not c.is_file():
            continue
        try:
            opts = read_jsonc(c).get("compilerOptions") or {}
        except (ValueError, AttributeError):
            warnings.append(f"{c.name} in {c.parent.name}/ could not be read; its aliases were ignored")
            continue
        base = os.path.relpath(c.parent / opts.get("baseUrl", "."), root).replace(os.sep, "/")
        scope = os.path.relpath(c.parent, root).replace(os.sep, "/")
        for pattern, targets in (opts.get("paths") or {}).items():
            aliases.append((scope, pattern, [posixpath.join(base, x) for x in targets]))
        if "baseUrl" in opts:
            aliases.append((scope, "*", [posixpath.join(base, "*")]))

    def file_for(path):
        c = posixpath.normpath(path)
        options = [c] + [c + e for e in EXT_TS] + [f"{c}/index{e}" for e in EXT_TS]
        m = re.search(r"\.([cm]?)jsx?$", c)
        if m:
            b = c[:m.start()]
            options += [b + e for e in (f".{m[1]}ts", ".ts", ".tsx")]
        return next((o for o in options if o in exists), None)

    def resolve(origin, spec):
        if spec.startswith("."):
            return file_for(posixpath.join(posixpath.dirname(origin), spec))
        for scope, pattern, targets in aliases:
            if not (scope.startswith(".") or origin.startswith(scope + "/")):
                continue
            head, star, tail = pattern.partition("*")
            if (star and spec.startswith(head) and spec.endswith(tail) and len(spec) >= len(head) + len(tail)) or spec == pattern:
                middle = spec[len(head):len(spec) - len(tail)] if star else ""
                for t in targets:
                    r = file_for(t.replace("*", middle))
                    if r:
                        return r
        for name, folder in packages.items():
            if spec == name or spec.startswith(name + "/"):
                rest = spec[len(name):].strip("/")
                for t in ([f"{folder}/{rest}", f"{folder}/src/{rest}"] if rest else [f"{folder}/src/index", f"{folder}/index"]):
                    r = file_for(t)
                    if r:
                        return r
        return None

    deps, types, lost = {}, {}, []
    for f in files:
        t = strip_comments((root / f).read_text(encoding="utf-8-sig", errors="replace"))
        targets = {}
        runtime = {m for r in IMPORTS for m in r.findall(t)}
        for spec in runtime | set(TYPE_ONLY.findall(t)):
            r = resolve(f, spec)
            if r:
                targets[r] = targets.get(r, False) or spec in runtime
            elif spec.startswith(".") and not re.search(r"\.(css|scss|sass|less|svg|png|jpe?g|webp|json|graphql|md|html|woff2?)(\?.*)?$", spec):
                lost.append(f"{f} -> {spec}")
        targets.pop(f, None)
        deps[f] = targets
        clean = TOKENS.sub(" ", t)
        abstract = len(re.findall(r"\binterface\s+[A-Za-z_$]", clean)) + len(re.findall(r"\babstract\s+class\s+[A-Za-z_$]", clean))
        concrete = len(re.findall(r"(?<!abstract )\bclass\s+[A-Za-z_$]", clean))
        types[f] = (abstract, abstract + concrete)
    if lost:
        warnings.append(f"{len(lost)} relative imports without a matching file, for example: {'; '.join(lost[:3])}")
    return deps, types, ignored, warnings


# ---------------------------------------------------------------- graph
def components(graph: dict[str, set[str]]) -> list[list[str]]:
    """Iterative Tarjan: returns only components with more than one module."""
    index, low, on_stack, stack, out, counter = {}, {}, set(), [], [], 0
    for start in sorted(graph):
        if start in index:
            continue
        work = [(start, iter(sorted(graph[start])))]
        index[start] = low[start] = counter
        counter += 1
        stack.append(start)
        on_stack.add(start)
        while work:
            v, it = work[-1]
            advanced = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on_stack.add(w)
                    work.append((w, iter(sorted(graph[w]))))
                    advanced = True
                    break
                if w in on_stack:
                    low[v] = min(low[v], index[w])
            if advanced:
                continue
            work.pop()
            if work:
                u = work[-1][0]
                low[u] = min(low[u], low[v])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on_stack.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                if len(comp) > 1:
                    out.append(sorted(comp))
    return sorted(out, key=lambda c: (-len(c), c))


def cycle_path(graph, comp):
    inside, start = set(comp), comp[0]
    queue, came = deque([start]), {start: None}
    while queue:
        v = queue.popleft()
        for w in sorted(graph[v] & inside):
            if w == start:
                c = []
                while v is not None:
                    c.append(v)
                    v = came[v]
                return c[::-1] + [start]
            if w not in came:
                came[w] = v
                queue.append(w)
    return comp


def measure(root: Path, language="auto", group="file", exclude=(), with_tests=False) -> dict:
    root = root.resolve()
    if not root.is_dir():
        raise BadInput(f"folder not found: {root}")
    others = {}
    if language == "auto":
        n = count_files(root)
        language = max(n, key=n.get)
        others = {k: v for k, v in n.items() if v and k != language}
    files, ignored = list_files(root, language, list(exclude), with_tests)
    if not files:
        raise BadInput("no modules to measure after exclusions")
    deps, types, ign, warnings = (extract_python if language == "python" else extract_ts)(root, files)
    ignored += ign
    warnings += [f"There are also {v} {k} files not measured; run again with --language {k}" for k, v in others.items()]
    skipped = {i["file"] for i in ign}
    key = (lambda f: f) if group == "file" else (lambda f: posixpath.dirname(f) or ".")
    graph, runtime_graph, counts, members = defaultdict(set), defaultdict(set), defaultdict(lambda: [0, 0]), defaultdict(int)
    for f, targets in deps.items():
        k = key(f)
        graph[k] |= {key(x) for x in targets if x not in skipped} - {k}
        runtime_graph[k] |= {key(x) for x, runs in targets.items() if runs and x not in skipped} - {k}
        counts[k][0] += types[f][0]
        counts[k][1] += types[f][1]
        members[k] += 1
    ca = defaultdict(int)
    for targets in list(graph.values()):
        for w in targets:
            ca[w] += 1
    modules = []
    for k in graph:
        ce, c, (ab, tot) = len(graph[k]), ca[k], counts[k]
        i = ce / (c + ce) if c + ce else 0.0
        A = ab / tot if tot else 0.0
        d = abs(A + i - 1)
        hint = None
        if c == 0 and ce >= 5:
            hint = "possible entry point or composition root"
        elif tot and ab == tot:
            hint = "abstractions only"
        elif posixpath.basename(k) in ("__init__.py", "index.ts", "index.js", "index.tsx"):
            hint = "re-exports other modules?"
        elif c and not tot:
            hint = "no classes: A is 0 by convention"
        modules.append({"id": k, "ca": c, "ce": ce, "i": round(i, 2), "a": round(A, 2), "d": round(d, 2),
                        "priority": round(d * c, 2), "abstract_types": ab, "total_types": tot,
                        "files": members[k], "depends_on": sorted(graph[k]), "hint": hint})
    modules.sort(key=lambda m: (-m["priority"], -m["ca"], m["id"]))
    cycles = [{"modules": c, "example": cycle_path(runtime_graph, c)} for c in components(runtime_graph)]
    with_types = components(graph)
    if with_types != [c["modules"] for c in cycles]:
        warnings.append("Imports used only for types count in Ca and Ce, but not in cycles; "
                        f"with them, there would be {len(with_types)} groups with a cycle, the largest with {len(with_types[0])} modules")
    if language == "ts":
        warnings.append("TypeScript/JavaScript extraction by text patterns: imports built at runtime do not show up")
    return {"version": VERSION, "language": language, "granularity": group, "with_tests": with_tests, "ref": None,
            "modules": modules, "cycles": cycles, "ignored": ignored, "warnings": warnings}


# ---------------------------------------------------------------- git
def git(folder: Path, *args) -> bytes:
    try:
        r = subprocess.run(["git", "-C", str(folder), *args], capture_output=True)
    except FileNotFoundError:
        raise Missing("git not found") from None
    if r.returncode:
        raise BadInput("git: " + r.stderr.decode("utf-8", "replace").strip())
    return r.stdout


def measure_ref(root: Path, ref: str, **opts) -> dict:
    if ref.startswith("-"):
        raise BadInput("invalid revision")
    top = Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    commit = git(root, "rev-parse", "--verify", ref + "^{commit}").decode().strip()
    rel = root.resolve().relative_to(top)
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp).resolve() / "tree"
        dest.mkdir()
        with tarfile.open(fileobj=io.BytesIO(git(top, "archive", "--format=tar", commit))) as tar:
            for m in tar:
                name = Path(m.name)
                useful = m.name.endswith(EXT["python"] + EXT["ts"]) or name.name in ("tsconfig.json", "jsconfig.json", "package.json")
                if m.isfile() and useful and not name.is_absolute() and ".." not in name.parts:
                    target = dest / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(tar.extractfile(m).read())
        if not (dest / rel).is_dir():
            raise BadInput(f"{rel.as_posix()} has no measurable code at {ref}")
        r = measure(dest / rel, **opts)
    r["ref"] = commit
    return r


def changes(root: Path, days: int, r: dict):
    out = git(root, "log", f"--since={days} days ago", "--name-only", "--format=%x00", "--relative", "--", ".")
    count = defaultdict(int)
    for block in out.decode("utf-8", "replace").split("\0"):
        files = {x.strip() for x in block.splitlines() if x.strip()}
        for k in files if r["granularity"] == "file" else {posixpath.dirname(x) or "." for x in files}:
            count[k] += 1
    for m in r["modules"]:
        m["changes"] = count[m["id"]]
    r["changes_days"] = days


def table(r: dict, top: int) -> str:
    ms, ch = r["modules"], "changes_days" in r
    L = [f"{len(ms)} modules ({r['language']}, by {r['granularity']}); {len(r['ignored'])} files ignored; "
         f"revision: {r['ref'] or 'working tree'}", "",
         "| Module | Ca | Ce | I | A | D | D×Ca |" + (" Commits |" if ch else "") + " Hint |",
         "|---|---|---|---|---|---|---|" + ("---|" if ch else "") + "---|"]
    for m in ms[:top]:
        L.append(f"| {m['id']} | {m['ca']} | {m['ce']} | {m['i']:.2f} | {m['a']:.2f} | {m['d']:.2f} | {m['priority']:.2f} |"
                 + (f" {m['changes']} |" if ch else "") + f" {m['hint'] or ''} |")
    if len(ms) > top:
        L += ["", f"{len(ms) - top} modules left out of this table. All of them are in the JSON (--output)."]
    sources = sorted(ms, key=lambda m: (-m["ce"], m["id"]))[:5]
    L += ["", "Highest Ce: " + ", ".join(f"{m['id']} ({m['ce']})" for m in sources if m["ce"]),
          "", f"Groups with a cycle: {len(r['cycles'])}"]
    L += [f"- {len(c['modules'])} modules; example: " + " -> ".join(c["example"]) for c in r["cycles"][:10]]
    if len(r["cycles"]) > 10:
        L.append(f"- {len(r['cycles']) - 10} more in the JSON")
    return "\n".join(L + [""] * bool(r["warnings"]) + [f"Warning: {w}" for w in r["warnings"]])


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--language", choices=["auto", "python", "ts"], default="auto", help="ts includes JavaScript, Vue and Svelte")
    p.add_argument("--group", choices=["file", "folder"], default="file")
    p.add_argument("--exclude", action="append", default=[], metavar="GLOB", help="path relative to the folder; may repeat")
    p.add_argument("--with-tests", action="store_true", help="includes tests, ignored by default")
    p.add_argument("--ref", help="measures a Git revision in a temporary folder, without touching the working tree")
    p.add_argument("--changes", type=int, metavar="DAYS", help="adds the number of commits per module in the period")
    p.add_argument("--output", type=Path, help="writes the full JSON to this file")
    p.add_argument("--format", choices=["table", "json"], default="table", help="what to print")
    p.add_argument("--top", type=int, default=10)
    a = p.parse_args(argv)
    opts = dict(language=a.language, group=a.group, exclude=a.exclude, with_tests=a.with_tests)
    try:
        if a.ref and a.changes:
            raise BadInput("--changes only applies to the working tree; do not combine it with --ref")
        r = measure_ref(a.folder, a.ref, **opts) if a.ref else measure(a.folder, **opts)
        if a.changes:
            changes(a.folder, a.changes, r)
        text = json.dumps(r, ensure_ascii=False, indent=1)
        if a.output:
            a.output.write_text(text, encoding="utf-8")
    except BadInput as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except Missing as e:
        print(f"error: {e}", file=sys.stderr)
        return 3
    except OSError as e:
        print(f"error: {e.strerror}: {e.filename}", file=sys.stderr)
        return 2
    print(text if a.format == "json" else table(r, a.top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
