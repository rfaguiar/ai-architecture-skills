"""OpenTelemetry exporter that writes spans to a local file, in the format of check_spans.py. Uses no network.

Usage, in the capture script:
    provider.add_span_processor(SimpleSpanProcessor(LocalExporter("spans.jsonl")))
Do not register the production exporter alongside it: the capture uses synthetic data.
"""
import json
import threading
from pathlib import Path

from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult
from opentelemetry.trace import StatusCode

STATUS = {StatusCode.OK: "ok", StatusCode.ERROR: "error", StatusCode.UNSET: "unset"}


class LocalExporter(SpanExporter):
    def __init__(self, path):
        self.path, self.lock = Path(path), threading.Lock()

    def export(self, spans):
        lines = [json.dumps({
            "trace": format(s.context.trace_id, "032x"), "id": format(s.context.span_id, "016x"),
            "parent": format(s.parent.span_id, "016x") if s.parent else None,
            "name": s.name, "status": STATUS[s.status.status_code], "status_message": s.status.description or "",
            "duration_ms": round((s.end_time - s.start_time) / 1e6, 2),
            "attributes": dict(s.attributes or {}),
            "events": [{"name": e.name, "attributes": dict(e.attributes or {})} for e in s.events],
        }, ensure_ascii=False, default=list) for s in spans]
        with self.lock, self.path.open("a", encoding="utf-8") as f:
            f.write("".join(x + "\n" for x in lines))
        return SpanExportResult.SUCCESS
