"""Stores and reads summaries in Postgres (simplified to memory in this slice)."""
_TABLE = {}


def store(sid, tenant, **fields):
    _TABLE.setdefault(sid, {"id": sid, "tenant": tenant}).update(fields)


def read(sid):
    return _TABLE.get(sid)
