"""Chooses filters before retrieval."""
RULES = [
    (("error", "failure", "500"), "runbook"),
    (("deadline", "sla", "plan"), "policy"),
    (("how", "configure", "where", "what", "email"), "faq"),
]


def plan(question):
    q = question.lower()
    for words, doc_type in RULES:
        if any(w in q for w in words):
            return {"type": doc_type}
    return {}
