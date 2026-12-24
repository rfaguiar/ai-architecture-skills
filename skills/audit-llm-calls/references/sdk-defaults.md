# Where to find retries and timeouts

The numbers change between versions: read the installed code. Only the names are here.

## Finding the version and the default

```bash
python -c "import importlib.metadata as m; print(m.version('openai'))"
python -c "import openai, pathlib; print(pathlib.Path(openai.__file__).parent)"   # then search for MAX_RETRIES and TIMEOUT
npm ls openai @anthropic-ai/sdk ai                                                 # then search for maxRetries in node_modules
```

## Parameters

| Layer | Attempts | Timeout |
|---|---|---|
| Official OpenAI and Anthropic SDKs, Python | `max_retries` on the client or in `with_options` | `timeout`, per attempt |
| The same, JavaScript | `maxRetries` | `timeout`, in milliseconds |
| LangChain | `max_retries` on the model, passed to the SDK; `with_retry` adds another layer | `timeout` or `request_timeout` |
| Vercel AI SDK | `maxRetries` per call | `abortSignal` |
| LiteLLM, library | `num_retries`, `fallbacks` | `timeout` |
| LiteLLM, proxy | `num_retries`, `fallbacks` and `allowed_fails` in the configuration | `request_timeout`, `timeout` per model |
| `tenacity`, `p-retry`, a custom decorator | `stop_after_attempt`, `retries` | Usually none |
| Queue or worker | Message redelivery | Visibility timeout |
| HTTP proxy, service mesh, load balancer | Retry policy | Read timeout and idle timeout |

`max_retries=2` means **3 attempts**. `stop_after_attempt(3)` means 3 attempts. Check which of the two conventions each layer uses.

## Pitfalls

- A streaming read timeout measures the gap between chunks, not the total. To bound the total, use your own deadline.
- `except Exception` with retry repeats 401s and programming errors.
- Two clients created in different places may have different settings.
- To eliminate the multiplication, choose the layer that knows whether the operation can be repeated and set 1 attempt in the others.

## Prove instead of deducing

Point the SDK at a local server that always returns 500 and count the requests. The base URL is usually configurable (`base_url` or `baseURL`). The measured number is worth more than reading the code.
