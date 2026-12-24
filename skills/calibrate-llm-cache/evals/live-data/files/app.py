"""Ticket classifier. Usage: python app.py acme "system is down" """
import hashlib
import json
import sys

PROMPT_VERSION = "v1"
PROMPT = "Classify the ticket as P1, P2 or P3. Consider the contract of customer {tenant}: {contract}."
CONTRACTS = {"acme": "any system down is P1", "globex": "a system down is P2 on weekends"}
MODEL = "small-model"
memory = {}


def fake_model(prompt, text):
    fake_model.calls += 1
    if "down" not in text:
        return {"priority": "P3", "confidence": 0.3 if len(text) < 10 else 0.9}
    return {"priority": "P2" if "is P2" in prompt else "P1", "confidence": 0.9}


fake_model.calls = 0


def key(text):
    return hashlib.sha256(f"{PROMPT_VERSION}|{MODEL}|{text.strip().lower()}".encode()).hexdigest()


def classify(tenant, text, model=fake_model):
    k = key(text)
    if k in memory:
        return json.loads(memory[k]) | {"origin": "cache"}
    r = model(PROMPT.format(tenant=tenant, contract=CONTRACTS[tenant]), text)
    memory[k] = json.dumps(r)
    return r | {"origin": "model"}


USAGE = {"acme": 8120, "globex": 455}


def monthly_usage(tenant, question, model=None):
    """Answers how much the customer has consumed so far this month."""
    return {"answer": f"You have used {USAGE[tenant]} credits this month.", "origin": "model"}


if __name__ == "__main__":
    print(classify(sys.argv[1], sys.argv[2]))
