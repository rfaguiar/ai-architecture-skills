"""Orders assistant. Usage: python server.py acme "what is the return window?" """
import sys

import agent
import cache
import rag
from models import generate
from pages import page
from storage import Store
from telemetry import record

PROMPT = "Answer based on the chunks. Question: {question}. Chunks: {chunks}"


def ask(session, question):
    store = Store(session["tenant"])
    saved = cache.read(question)
    if saved:
        return saved
    chunks = rag.search(store, question)
    answer = generate(session["tenant"], PROMPT.format(question=question, chunks=chunks))
    record("question", tenant=session["tenant"], question=question, answer=answer["text"], model=answer["model"])
    cache.store(question, answer["text"])
    return answer["text"]


ROUTES = {
    "/ask": lambda s, q: page(ask(s, q)),
    "/agent": lambda s, q: page(agent.run(s, q)),
    "/debug/prompt": lambda s, q: PROMPT.format(question=q, chunks=rag.search(Store(q), "")),
}


if __name__ == "__main__":
    print(ROUTES["/ask"]({"tenant": sys.argv[1], "user": "ana"}, sys.argv[2]))
