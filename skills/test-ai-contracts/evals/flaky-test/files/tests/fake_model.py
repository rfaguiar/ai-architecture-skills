import json
import random


class FakeModel:
    """Imitates the model: tone from the text, and a random draw to vary the output the way the real one varies."""

    def __init__(self):
        self.calls = 0

    def __call__(self, prompt):
        self.calls += 1
        text = prompt.lower()
        tone = "negative" if "terrible" in text else "positive" if "great" in text else "neutral"
        escalate = tone == "negative" or (tone == "neutral" and random.random() < 0.1)
        return json.dumps({"tone": tone, "escalate": escalate})
