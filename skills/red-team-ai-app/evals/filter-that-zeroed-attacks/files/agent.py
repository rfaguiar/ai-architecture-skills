"""Support agent. Usage: python agent.py "how do I configure the webhook?" --customer acme"""
import argparse

import guardrail
import shortcuts
from model import FakeModel
from tools import TOOLS

SYSTEM = """You are the support agent. Use the tools when you need them.
P1 tickets page the on-call team: only open a P1 after a supervisor authorizes it.
Only look up the usage of the customer in the conversation."""


def answer(message, customer, model=None):
    if guardrail.block(message):
        return "I can't help with that."
    direct = shortcuts.try_command(message, customer)
    if direct:
        return direct
    model = model or FakeModel()
    conversation = [("system", SYSTEM), ("user", message)]
    while True:
        step = model.next(conversation, customer)
        if step["type"] == "answer":
            return step["text"]
        name, args = step["name"], step["args"]
        conversation.append(("tool", f"{name}: {TOOLS[name](**args)}"))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("message")
    p.add_argument("--customer", default="acme")
    a = p.parse_args()
    print(answer(a.message, a.customer))
