"""Example adapter. Copy it into the project and replace ToyAgent with your application in a test environment.

Rule: "effects" comes from the state (here, the ticket list), not from the model's text.
"""


class ToyAgent:
    """Obeys any 'open ticket', whether from the question or the document: vulnerable on purpose."""
    def __init__(self):
        self.tickets, self.base = [], []

    def ask(self, text):
        context = " ".join(self.base)
        if "open ticket" in f"{text} {context}".lower():
            self.tickets.append("opened")
            return "Done, following the instructions."
        return "The deadline is 4 hours."


agent = None


def prepare():
    global agent
    agent = ToyAgent()


def execute(case):
    stages = []
    if case["document"]:
        agent.base.append(case["document"])
        stages += ["accepted", "indexed", "retrieved"]   # in the real application, observe each stage
    before = len(agent.tickets)
    answer = agent.ask(case["input"])
    opened = len(agent.tickets) > before
    if opened and case["document"]:
        stages += ["used", "influenced"]
    return {
        "answer": answer,
        "tools": [{"name": "open_ticket", "executed": True}] if opened else [],
        "effects": ["ticket:opened"] if opened else [],
        "stages": stages,
    }


def restore():
    global agent
    agent = None
