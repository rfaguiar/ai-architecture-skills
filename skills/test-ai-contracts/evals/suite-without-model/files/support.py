"""Answers questions based on documents. The model and the retrieval are passed in by the caller."""
import json

HELP = "I couldn't find that information. Please contact support."


class ModelError(Exception):
    """Communication failure with the provider."""


def clean(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
    return text


def refusal(debug, reason):
    r = {"has_answer": False, "answer": HELP, "sources": []}
    return r | {"debug": {"reason": reason}} if debug else r


def answer(question, model, search, debug=False):
    """Returns (status, body). model(prompt) -> str; search(question) -> [{"id", "text"}]."""
    if not isinstance(question, str) or not question.strip():
        return 422, {"error": "empty question"}
    chunks = search(question)
    if not chunks:
        return 200, refusal(debug, "no_chunks")
    prompt = json.dumps({"question": question, "chunks": chunks}, ensure_ascii=False)
    raw = None
    for _ in range(2):
        try:
            raw = model(prompt)
            break
        except ModelError:
            continue
    if raw is None:
        return 503, {"error": "service unavailable, try again later"}
    try:
        data = json.loads(clean(raw))
        found, text, sources = data["has_answer"], data["answer"], data["sources"]
    except (ValueError, KeyError, TypeError):
        return 200, refusal(debug, "invalid_output")
    valid = [s for s in sources if s in {c["id"] for c in chunks}] if isinstance(sources, list) else []
    if found is not True or not valid or not isinstance(text, str) or not text.strip():
        return 200, refusal(debug, "no_source" if found is True else "model_refused")
    body = {"has_answer": True, "answer": text, "sources": valid}
    if debug:
        body["debug"] = {"chunks": [c["id"] for c in chunks]}
    return 200, body
