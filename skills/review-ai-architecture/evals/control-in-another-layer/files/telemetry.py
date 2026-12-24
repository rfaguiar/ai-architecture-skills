import json
import logging

log = logging.getLogger("assistant")


def record(event, **fields):
    log.info(json.dumps({"event": event, **fields}, ensure_ascii=False))
