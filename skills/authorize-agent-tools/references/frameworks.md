# Where to intercept

Common principle: the policy sits at the point that **executes** the tool, and the original function is no longer reachable any other way. Check the names in the installed version.

## Your own loop (provider SDK)

```python
for call in model_response.tool_calls:
    output = policy.execute(call.name, call.arguments, context, implementations)
    messages.append(tool_result(call.id, output))
```

The `context` is created once per run, outside the loop, after authentication. Also limit the number of turns: the policy counts tools, not model calls.

## LangChain and LangGraph

Checked against LangChain 1.7.

```python
from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, ModelCallLimitMiddleware
from langchain_core.messages import ToolMessage

class Authorize(AgentMiddleware):
    def __init__(self, policy, context):
        super().__init__()
        self.policy, self.context = policy, context

    def wrap_tool_call(self, request, handler):
        c = request.tool_call
        d = self.policy.decide(c["name"], c["args"], self.context)
        if not d.allowed:
            return ToolMessage(content=d.reason, tool_call_id=c["id"], name=c["name"], status="error")
        return handler(request.override(tool_call={**c, "args": d.effective_args}))

agent = create_agent(model, tools=tools,
                     middleware=[Authorize(policy, context), ModelCallLimitMiddleware(run_limit=10)])
```

- `wrap_tool_call` only covers `invoke`. If the project uses `ainvoke` or `astream`, also implement `awrap_tool_call`.
- `decide` does not log. Call your logger in both branches.
- `HumanInTheLoopMiddleware` pauses by tool name and lets the person decide on that call. It requires a durable checkpointer in production. Check that the approved arguments are the ones executed.

## MCP

- **You are the server:** apply the policy inside the tool handler. The identity comes from the token validated on the connection, never from an argument. Tool annotations, such as read-only, are hints to the client, not a control.
- **You are the client:** third-party server tools change without notice. Keep an allowlist per server and name, and treat descriptions and results as untrusted text.

## Queues and tasks

Decide when enqueuing **and** when executing: the approval may expire in the queue. Carry tenant and user in an envelope signed by the application, outside the content the model generated.
