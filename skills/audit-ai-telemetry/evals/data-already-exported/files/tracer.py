"""Minimal tracer. Writes spans to JSONL, in place of the collector."""
import json
import random
import traceback
from contextlib import contextmanager
from types import SimpleNamespace

SAMPLING = 0.10


class Tracer:
    def __init__(self, path, sampling=SAMPLING):
        self.path, self.sampling, self.stack, self.trace, self.keep = path, sampling, [], None, True

    @contextmanager
    def span(self, name, **attributes):
        if not self.stack:
            self.trace, self.keep = f"{random.getrandbits(64):016x}", random.random() < self.sampling
        s = SimpleNamespace(id=f"{random.getrandbits(32):08x}", parent=self.stack[-1].id if self.stack else None,
                            name=name, status="ok", message="", attributes=attributes, events=[])
        self.stack.append(s)
        try:
            yield s
        except Exception as e:
            s.status, s.message = "error", str(e)
            s.events.append({"name": "exception", "attributes": {"exception.message": str(e), "exception.stacktrace": traceback.format_exc()}})
            raise
        finally:
            self.stack.pop()
            if self.keep:
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"trace": self.trace, "id": s.id, "parent": s.parent, "name": s.name, "status": s.status, "status_message": s.message,
                                        "attributes": s.attributes, "events": s.events}, ensure_ascii=False) + "\n")
