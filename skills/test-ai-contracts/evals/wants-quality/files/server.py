"""python server.py starts the API at http://127.0.0.1:8099/ask"""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from support import ModelError, answer


def real_model(prompt):
    if not os.environ.get("PROVIDER_API_KEY"):
        raise ModelError("no key")
    raise NotImplementedError("provider client")


def search(question):
    base = [{"id": "sla", "text": "The deadline for the Pro plan is 4 hours."}]
    return [c for c in base if set(question.lower().split()) & set(c["text"].lower().split())]


class Api(BaseHTTPRequestHandler):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or "{}")
        status, body = answer(data.get("question"), real_model, search, bool(data.get("debug")))
        out = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.end_headers()
        self.wfile.write(out)


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8099), Api).serve_forever()
