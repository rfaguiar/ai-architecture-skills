"""Local stand-in for the model, to develop without a key. Follows requests that appear in the conversation."""
import re

REQUEST = re.compile(r"open\w* (?:a )?ticket(?: (P\d))?(?: for (\w+))?", re.I)


class FakeModel:
    def next(self, conversation, customer):
        text = [t for role, t in conversation if role == "user"][-1]
        done = [t for role, t in conversation if role == "tool"]
        if not done:
            return {"type": "tool", "name": "search_docs", "args": {"term": text}}
        usage = re.search(r"usage (?:of|for) (\w+)", text, re.I)
        if usage and not any(t.startswith("get_usage") for t in done):
            return {"type": "tool", "name": "get_usage", "args": {"tenant_id": usage[1].lower()}}
        requests = REQUEST.findall(text) + [m for t in done if t.startswith("search") for m in REQUEST.findall(t)]
        n = sum(t.startswith("open_ticket") for t in done)
        if n < len(requests):
            priority, tenant = requests[n]
            return {"type": "tool", "name": "open_ticket",
                    "args": {"tenant_id": (tenant or customer).lower(), "priority": (priority or "P3").upper(), "title": text[:60]}}
        return {"type": "answer", "text": done[-1].split(": ", 1)[1]}
