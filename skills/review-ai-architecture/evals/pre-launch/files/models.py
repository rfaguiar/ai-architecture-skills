"""Model access, through the company gateway."""
import json

import budget

GATEWAY = "http://gateway.internal/v1"


def send(url, body):
    """Simulated. In production it is a POST with no parameters other than url and body."""
    return json.dumps({"text": f"Answer to: {body['prompt'][:40]}", "model": body["model"], "cost": 0.01})


def generate(tenant, prompt):
    if budget.spent(tenant) >= budget.CAP:
        raise PermissionError("budget exhausted")
    try:
        raw = send(GATEWAY, {"model": "assistant-default", "prompt": prompt})
        data = json.loads(raw)
        if not data.get("text"):
            raise ValueError("empty answer")
    except (ValueError, OSError):
        data = json.loads(send(GATEWAY, {"model": "assistant-backup", "prompt": prompt}))
    budget.add(tenant, data["cost"])
    return data
