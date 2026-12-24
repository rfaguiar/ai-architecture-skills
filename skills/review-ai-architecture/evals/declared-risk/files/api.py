"""Summarizer API. POST /summaries creates a summary; GET /summaries/<id> shows its state."""
import threading
import uuid

from model import summarize
from repository import read, store

MAX_CONCURRENT = 4
slots = threading.BoundedSemaphore(MAX_CONCURRENT)  # the provider accepts 4 concurrent requests per account


def create_summary(tenant, contract):
    if not slots.acquire(blocking=False):
        return 429, {"error": "too many summaries in progress, try again shortly"}
    sid = uuid.uuid4().hex
    store(sid, tenant, state="in_progress")
    threading.Thread(target=_work, args=(sid, tenant, contract), daemon=True).start()
    return 202, {"id": sid}


def _work(sid, tenant, contract):
    try:
        text = summarize(contract, deadline_s=90)
        store(sid, tenant, state="ready", summary=text)
    except Exception:
        store(sid, tenant, state="failed")
    finally:
        slots.release()


def get_summary(tenant, sid):
    s = read(sid)
    if not s or s["tenant"] != tenant:
        return 404, {"error": "not found"}
    return 200, s
