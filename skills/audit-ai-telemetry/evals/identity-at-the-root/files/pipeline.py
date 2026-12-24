"""Question pipeline. Usage: python pipeline.py --account A --user U --case normal|no-answer|provider-error"""
import argparse
import uuid

from tracer import Tracer

DOCS = {"sla": "The deadline for the Pro plan is 4 hours.", "password": "Change your password in your profile."}


def answer(account, user, question, case, tracer):
    run_id = uuid.uuid4().hex[:12]
    with tracer.span("request", **{"app.run_id": run_id, "customer.account": account, "enduser.id": user}) as root:
        with tracer.span("search") as s:
            ids = [d for d, t in DOCS.items() if set(question.lower().split()) & set(t.lower().split())]
            s.attributes["rag.results"] = len(ids)
        if not ids or case == "no-answer":
            root.attributes["app.result"] = "refused"
            return run_id, "I could not find it."
        with tracer.span("generation", **{"gen_ai.request.model": "cloud-large-2", "app.prompt_version": "p7"}) as s:
            if case == "provider-error":
                s.status, root.status = "error", "error"
                s.attributes["error.type"] = "ProviderUnavailable"
                root.attributes["app.result"] = "failed"
                return run_id, "Try again later."
            text = "The deadline is 4 hours."
            s.attributes["gen_ai.usage.output_tokens"] = len(text.split())
        root.attributes["app.result"] = "answered"
        return run_id, text


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--account", default="account-test-01")
    p.add_argument("--user", default="user-test-01")
    p.add_argument("--case", default="normal")
    p.add_argument("--question", default="what is the deadline for the pro plan")
    p.add_argument("--output", default="spans.jsonl")
    a = p.parse_args()
    print(answer(a.account, a.user, a.question, a.case, Tracer(a.output)))
