import json
import math
import re
from collections import Counter
from pathlib import Path

INDEX = Path(__file__).parent / "index.json"
STOPWORDS = {"the", "a", "an", "of", "for", "is", "are", "what", "which", "to", "in", "on", "and", "my", "our"}


def terms(text):
    return Counter(t for t in re.findall(r"[\w@-]+", text.lower()) if t not in STOPWORDS)


def compare(a, b):
    a, b = terms(a), terms(b)
    norm = math.sqrt(sum(v * v for v in a.values()) * sum(v * v for v in b.values()))
    return round(sum(a[t] * b[t] for t in a) / norm, 3) if norm else 0.0


def search(question, filters, k):
    chunks = json.loads(INDEX.read_text(encoding="utf-8"))
    chunks = [c for c in chunks if all(c["metadata"].get(f) == v for f, v in filters.items())]
    scored = [c | {"score": compare(question, c["text"])} for c in chunks]
    return sorted(scored, key=lambda c: c["score"], reverse=True)[:k]


def rerank(question, found):
    return [f for f in found if f["score"] > 0]
