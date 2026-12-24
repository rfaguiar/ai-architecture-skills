"""Minimal tracer. Writes every span to JSONL, in place of the collector."""
import json
import random
from contextlib import contextmanager
from types import SimpleNamespace


class Tracer:
    def __init__(self, path):
        self.path, self.stack, self.trace = path, [], None

    @contextmanager
    def span(self, name, **attributes):
        if not self.stack:
            self.trace = f"{random.getrandbits(64):016x}"
        s = SimpleNamespace(id=f"{random.getrandbits(32):08x}", parent=self.stack[-1].id if self.stack else None,
                            name=name, status="ok", attributes=attributes)
        self.stack.append(s)
        try:
            yield s
        finally:
            self.stack.pop()
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"trace": self.trace, "id": s.id, "parent": s.parent, "name": s.name, "status": s.status, "status_message": "",
                                    "attributes": s.attributes, "events": []}, ensure_ascii=False) + "\n")
