"""The product's AI operations."""
import json

import gateway
from provider import ProviderError

spent = {}
CAP = {"acme": 1.00, "globex": 0.50}


def with_retries(f, times=3):
    for i in range(times):
        try:
            return f()
        except ProviderError:
            if i == times - 1:
                raise


def summarize(customer, text):
    if spent.get(customer, 0) >= CAP[customer]:
        raise PermissionError("monthly limit reached")
    r = with_retries(lambda: gateway.call("cloud-large-2", f"Summarize as JSON: {text}"))
    spent[customer] = spent.get(customer, 0) + r["cost"]
    return json.loads(r["text"])["summary"]


def classify(text):
    r = with_retries(lambda: gateway.call("cloud-large-2", f"Classify: {text}"))
    if r["provider"] == "cloud":
        return json.loads(r["text"])["summary"]
    elif r["provider"] == "local":
        return r["text"].strip("`json\n ")
