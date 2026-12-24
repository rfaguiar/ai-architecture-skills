#!/usr/bin/env python3
"""Compares the source, the manifest and the exported index of a RAG. Read-only.

Index (JSONL, one chunk per line): {"id": "...", "file": "relative/path.md", "hash": "sha256 of the file", "metadata": {}}
Manifest (JSON, optional): {"relative/path.md": "hash"} or {"path": {"hash": "..."}}
Exit: 0 no divergence; 1 divergence found; 2 invalid input. Prints no content.
"""
import argparse
import fnmatch
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def read_index(p, hash_field):
    chunks = []
    for n, line in enumerate(p.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            c = json.loads(line)
            meta = c.get("metadata") or {}
            chunks.append({"id": str(c["id"]), "file": c["file"].replace("\\", "/").removeprefix("./"),
                           "hash": c.get(hash_field) or meta.get(hash_field), "meta": meta})
        except (ValueError, KeyError, AttributeError, TypeError):
            raise ValueError(f"index, line {n}: expected JSON with id and file") from None
    return chunks


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sources", type=Path, required=True)
    p.add_argument("--index", type=Path, required=True)
    p.add_argument("--manifest", type=Path)
    p.add_argument("--pattern", default="*", help="which source files should be in the index, for example *.md")
    p.add_argument("--hash-field", default="hash")
    p.add_argument("--hash-rule", choices=["bytes", "text", "unknown"], default="bytes",
                   help="how the project computes the hash: file bytes; UTF-8 text with LF line breaks; or another rule")
    a = p.parse_args(argv)
    try:
        if not a.sources.is_dir():
            raise ValueError(f"folder not found: {a.sources}")
        chunks = read_index(a.index, a.hash_field)
        manifest = None
        if a.manifest:
            raw = json.loads(a.manifest.read_text(encoding="utf-8-sig"))
            manifest = {k.replace("\\", "/"): v if isinstance(v, str) else (v or {}).get(a.hash_field) for k, v in raw.items()}
        sources = {}
        for f in sorted(a.sources.rglob("*")):
            rel = f.relative_to(a.sources).as_posix()
            if f.is_file() and fnmatch.fnmatch(rel, a.pattern):
                b = f.read_bytes()
                if a.hash_rule == "text":
                    b = b.decode("utf-8-sig").replace("\r\n", "\n").encode()
                sources[rel] = hashlib.sha256(b).hexdigest()
    except (OSError, ValueError, AttributeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    by_file = defaultdict(set)
    values = defaultdict(Counter)
    for c in chunks:
        by_file[c["file"]].add(c["hash"])
        for k, v in c["meta"].items():
            if k != a.hash_field and isinstance(v, (str, int, bool, type(None))):
                values[k][str(v)] += 1
    r = {"new": sorted(set(sources) - set(by_file)), "removed": sorted(set(by_file) - set(sources)), "changed": [], "same": [],
         "mixed_versions": [], "no_hash": [], "not_comparable": [],
         "duplicate": sorted(i for i, n in Counter(c["id"] for c in chunks).items() if n > 1)}
    for k in sorted(set(sources) & set(by_file)):
        hs = by_file[k]
        if len(hs - {None}) > 1:
            r["mixed_versions"].append(k)
        elif None in hs:
            r["no_hash"].append(k)
        elif a.hash_rule == "unknown":
            r["not_comparable"].append(k)
        else:
            r["same" if hs == {sources[k]} else "changed"].append(k)
    warnings = []
    if by_file and not r["same"] and len(r["changed"]) > 1:
        warnings.append("No hash matches: the project may compute the hash another way. Read the indexer and try --hash-rule")
    if by_file and set(sources).isdisjoint(by_file):
        warnings.append("No path matches: check that 'file' is relative to --sources")
    if manifest is not None:
        r["manifest_without_index"] = sorted(k for k in set(manifest) - set(by_file))
        r["index_without_manifest"] = sorted(k for k in set(by_file) - set(manifest))
        r["manifest_differs_from_index"] = sorted(k for k in set(manifest) & set(by_file) if by_file[k] - {None} and by_file[k] - {None} != {manifest[k]})
    total = len(chunks)
    r["metadata"] = {k: ({"distinct": len(c), "missing_in": total - sum(c.values()), "values": dict(c.most_common(20))} if len(c) <= 50
                         else {"distinct": len(c), "missing_in": total - sum(c.values())}) for k, c in sorted(values.items())}
    bad = [k for k, v in r.items() if k not in ("same", "metadata", "not_comparable") and v]
    print(json.dumps({"version": 1, "chunks": total, "files_in_source": len(sources), "files_in_index": len(by_file),
                      "divergences": bad, **r, "warnings": warnings}, ensure_ascii=False, indent=1))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
