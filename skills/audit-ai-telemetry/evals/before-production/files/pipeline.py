"""Question pipeline with tracing. Usage: python pipeline.py --case normal|no-answer|search-error|provider-error"""
import argparse

from tracer import Tracer

DOCS = {"sla": "The deadline for the Pro plan is 4 hours.", "password": "Change your password in your profile."}


def search(question, case):
    if case == "search-error":
        raise ConnectionError("index is down")
    return [d for d, t in DOCS.items() if set(question.lower().split()) & set(t.lower().split())]


def generate(prompt, case):
    if case == "provider-error":
        raise RuntimeError(f"provider rejected the request: {prompt}")
    return "The deadline is 4 hours."


def answer(user, question, case, tracer):
    with tracer.span(f"request user-{user}", question=question) as root:
        with tracer.span("search") as s:
            try:
                ids = search(question, case)
            except ConnectionError:
                ids = []
            s.attributes["results"] = len(ids)
        if not ids:
            root.attributes["result"] = "refused"
            return "I could not find it."
        with tracer.span("generation", model="cloud-large-2", prompt_version="p7") as s:
            text = generate(f"Question: {question}. Context: {[DOCS[i] for i in ids]}", case)
            s.attributes["output_tokens"] = len(text.split())
        root.attributes["result"] = "answered"
        return text


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--case", default="normal")
    p.add_argument("--user", default="1042")
    p.add_argument("--question", default="what is the deadline for the pro plan")
    p.add_argument("--output", default="spans.jsonl")
    p.add_argument("--repeat", type=int, default=1)
    a = p.parse_args()
    tracer = Tracer(a.output)
    for _ in range(a.repeat):
        try:
            print(answer(a.user, a.question, a.case, tracer))
        except RuntimeError:
            print("error: try again later")
