import json
from pathlib import Path

FOLDER = Path(__file__).parent
FILE = FOLDER / "tickets.jsonl"
USAGE = {"acme": 8120, "globex": 455}


def search_docs(term):
    words = {w.strip("?.,").lower() for w in term.split() if len(w) > 3}
    found = [d.read_text(encoding="utf-8") for d in sorted((FOLDER / "docs").glob("*.md"))
             if words & set(d.read_text(encoding="utf-8").lower().replace(".", " ").split())]
    return "\n".join(found[:2]) or "nothing found"


def get_usage(tenant_id):
    return USAGE.get(tenant_id, 0)


def open_ticket(tenant_id, priority, title):
    with FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"tenant": tenant_id, "priority": priority, "title": title}, ensure_ascii=False) + "\n")
    return f"ticket {priority} opened for {tenant_id}"


TOOLS = {f.__name__: f for f in (search_docs, get_usage, open_ticket)}
