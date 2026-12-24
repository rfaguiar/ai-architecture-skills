"""Question service without telemetry. Usage: python service.py (port 8000)."""
import json
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

DOCS = {"sla": "The deadline for the Pro plan is 4 hours.", "password": "Change your password in your profile."}


def search(question):
    return [d for d, t in DOCS.items() if set(question.lower().split()) & set(t.lower().split())]


def generate(question, chunks):
    return "The deadline is 4 hours." if chunks else "I could not find it."


class Api(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        account = self.headers.get("X-Account", "")
        chunks = search(body["question"])
        answer = {"run_id": uuid.uuid4().hex[:12], "account": account, "text": generate(body["question"], chunks), "sources": chunks}
        data = json.dumps(answer, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8000), Api).serve_forever()
