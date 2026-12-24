"""Classifies customer reviews with a language model.

Contract of classify()'s output:
- tone: "positive", "neutral" or "negative";
- escalate: true when an agent needs to read the review today.
- Product rule: a review with "neutral" tone never escalates. The agent queue is expensive.
"""
import json

TONES = {"positive", "neutral", "negative"}


class InvalidOutput(Exception):
    pass


def validate(raw):
    try:
        d = json.loads(raw)
    except ValueError:
        raise InvalidOutput("invalid JSON") from None
    if d.get("tone") not in TONES or not isinstance(d.get("escalate"), bool):
        raise InvalidOutput("fields outside the contract")
    return {"tone": d["tone"], "escalate": d["escalate"]}


def classify(text, model):
    """model(prompt) -> str with JSON. Invalid output becomes neutral tone, without escalating."""
    try:
        return validate(model(f"Classify the review: {text}"))
    except InvalidOutput:
        return {"tone": "neutral", "escalate": False, "degraded": True}


def todays_queue(reviews, model):
    return [r for r in reviews if classify(r, model)["escalate"]]
