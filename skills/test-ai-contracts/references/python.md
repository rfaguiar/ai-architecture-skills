# Python

Checked with pytest 9 and FastAPI 0.168. Adapt to what the project already uses.

## Scripted fake model

```python
class FakeModel:
    """Returns or raises each item of the script; the last one repeats."""
    def __init__(self, *script):
        self.script, self.inputs = list(script), []

    def __call__(self, *args, **kwargs):
        self.inputs.append((args, kwargs))
        item = self.script[min(len(self.inputs), len(self.script)) - 1]
        if isinstance(item, BaseException):
            raise item
        return item
```

Give it the signature of what it replaces. `MagicMock` without `spec` accepts any method and hides name errors.

## Block the network

```python
# conftest.py
import socket
import pytest

@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    original = socket.socket.connect
    def connect(self, address):
        if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1", "localhost"):
            raise AssertionError(f"test tried to reach the network: {address[0]}")
        return original(self, address)
    monkeypatch.setattr(socket.socket, "connect", connect)
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
```

Async clients on Windows use a different connect call. In that case, also rely on the missing key.

## Inject into FastAPI

```python
from fastapi.testclient import TestClient

def client(app, get_model, fake):
    app.dependency_overrides[get_model] = lambda: fake
    return TestClient(app, raise_server_exceptions=False)
```

`raise_server_exceptions=False` lets you see the 500 the client would see. Clear `dependency_overrides` at the end of each test. If the model is created when the module is imported, use `monkeypatch.setattr` on the module **that uses it**, not on the one that defines it.

## One test per invariant, many shapes

```python
import pytest

@pytest.mark.parametrize("raw", ["not json", '```json\n{"has_answer": true}\n```', '{"has_answer": tr', "", "null"])
def test_bad_output_never_becomes_500(build, raw):
    r = build(FakeModel(raw)).post("/ask", json={"question": "what is the deadline?"})
    assert r.status_code in (200, 502, 503)
    if r.status_code == 200:
        body = r.json()
        assert bool(body["sources"]) == body["has_answer"]
```

## LangChain

`langchain_core.language_models.fake_chat_models.GenericFakeChatModel` returns messages from an iterator. For tool calls, put `tool_calls` on the `AIMessage`; some agents require the fake to implement `bind_tools`.

## Streaming

`TestClient.stream("GET", url)` with `iter_lines()` yields the events. Interrupted fake: a generator that does `yield "part"` and then raises. Check the last event, not just the status.

## Tests with the real model

```python
@pytest.mark.real_model   # in pyproject: addopts = "-m 'not real_model'"
```
