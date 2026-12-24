"""Rebuilds index.json from docs/. The first line of each document is "type: value"."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parent


def build_index():
    chunks = []
    for d in sorted((ROOT / "docs").glob("*.md")):
        header, body = d.read_text(encoding="utf-8").split("\n", 1)
        chunks.append({"id": d.stem, "file": d.name, "hash": hashlib.sha256(d.read_bytes()).hexdigest(),
                       "text": body.strip(), "metadata": {"type": header.split(":")[1].strip()}})
    (ROOT / "index.json").write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    build_index()
