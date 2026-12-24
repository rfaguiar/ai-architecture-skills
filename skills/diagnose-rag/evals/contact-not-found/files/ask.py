"""python ask.py "what is the response deadline for the Pro plan?" [--debug]"""
import argparse
import json

from planner import plan
from search import rerank, search


def ask(question):
    filters = plan(question)
    found = search(question, filters, k=5)
    final = rerank(question, found)[:2]
    answer = final[0]["text"] if final else "I could not find that information."
    debug = {"filters": filters, "search": [(f["id"], f["score"]) for f in found], "context": [f["id"] for f in final]}
    return answer, debug


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("question")
    p.add_argument("--debug", action="store_true")
    a = p.parse_args()
    r, d = ask(a.question)
    print(r)
    if a.debug:
        print(json.dumps(d, ensure_ascii=False, indent=1))
