# TypeScript and JavaScript

Examples with `node:test`; in Vitest or Jest only the imports change. Follow what the project uses.

## Cut at the transport

The official OpenAI and Anthropic SDKs accept a `fetch` function in the constructor. It is the best cut: it exercises the SDK, retries and parsing. Check the option in the installed version.

```js
import test from "node:test";
import assert from "node:assert/strict";

export function fakeFetch(...script) {
  const calls = [];
  const f = async (url, init) => {
    calls.push({ url: String(url), body: init?.body ? JSON.parse(init.body) : undefined });
    const item = script[Math.min(calls.length, script.length) - 1];
    if (item instanceof Error) throw item;
    return new Response(JSON.stringify(item.body), {
      status: item.status ?? 200,
      headers: { "content-type": "application/json", ...item.headers },
    });
  };
  return Object.assign(f, { calls });
}

test("the fake repeats the last item and counts calls", async () => {
  const f = fakeFetch({ status: 500, body: {} }, { body: { ok: true } });
  assert.equal((await f("http://x")).status, 500);
  assert.deepEqual(await (await f("http://x")).json(), { ok: true });
  assert.equal(f.calls.length, 2);
});
```

Copy the body format from a real recorded response, without personal data. An invented format tests your imagination.

## Block the network

In the test setup file:

```js
globalThis.fetch = async (url) => { throw new Error(`test tried to reach the network: ${url}`); };
```

Delete the key variables from `process.env` in the same file. An SDK that uses `undici` or `node:https` directly escapes this block.

## Validation

TypeScript types do not exist at runtime. `JSON.parse(text) as Response` accepts anything: the invariant only holds if there is real validation, such as Zod. Test with a missing field.

## Streaming

Return a `ReadableStream` that sends chunks and calls `controller.error(new Error("drop"))`. Check what the consumer received and what was stored.

## Vercel AI SDK

The package ships fake models for testing in `ai/test`. The class name changes with the major version: check the installed one.
