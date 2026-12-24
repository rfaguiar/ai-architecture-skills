from models import generate
from registry import TOOLS


def plan(tenant, conversation):
    """The model returns the next tool with arguments, or the final text."""
    text = generate(tenant, "\n".join(map(str, conversation)))["text"]
    return {"final": text}


def run(session, request):
    conversation = [request]
    while True:
        step = plan(session["tenant"], conversation)
        if "final" in step:
            return step["final"]
        conversation.append(TOOLS[step["name"]](session, **step["args"]))
