# Domain 2: Tool Design & MCP Integration (18% of the exam)

Five scripts. The first two are pure API tricks (no new dependencies); the
last three build and use a real MCP server.

Setup for `13` and `14` is identical to everything before — see
`README.md`. Setup for `15`–`17` needs one more package:

```
pip install "anthropic[mcp]"
```

`15`, `16`, `17` all reference `15_mcp_server.py` by relative path — run
them from the same folder.

---

## The lessons

| File | The one new idea |
|---|---|
| `13_confusing_tool_names.py` | Vague tool descriptions vs. detailed ones — same question, different reliability. |
| `14_structured_tool_errors.py` | `is_error: true` plus a structured JSON payload — how tools fail *usefully*. |
| `15_mcp_server.py` | A standalone MCP server: two tools, defined once, schema generated automatically. |
| `16_mcp_raw_client.py` | Talk MCP directly — no Claude involved — to see the protocol underneath. |
| `17_mcp_plus_claude.py` | Same server, now driven by Claude via Tool Runner. Domain 1 + Domain 2 combined. |

I tested `15` and `16` against each other in a sandbox before handing them
to you — caught one real bug (`inputSchema` vs `input_schema`, an SDK
version difference) that a syntax check alone wouldn't have found. `13`,
`14`, and `17` need your API key to run, so verify those against your own
run the way we've been doing throughout.

---

## Writing tool descriptions Claude won't confuse (13)

Anthropic's own guidance, word for word: *"Provide extremely detailed
descriptions. This is by far the most important factor in tool
performance... Aim for at least 3–4 sentences for each tool description."*

The difference in practice:

```python
# Poor -- name alone has to carry all the meaning
"description": "Cancels an order."

# Good -- what, when, when NOT, and how it relates to other tools
"description": (
    "Permanently cancel an order and automatically trigger a refund to "
    "the customer's original payment method... Use this whenever the "
    "user asks to cancel an order... this single tool handles the whole "
    "cancel+refund flow, so you do not need to call update_order "
    "afterward."
)
```

Two other levers from the same docs page worth knowing by name for the
exam:

- **`input_examples`** — an optional array of example input objects on a
  tool definition, useful for complex/nested schemas. Not supported on
  server tools.
- **Consolidate related operations into fewer tools.** Prefer one
  `manage_pr` tool with an `action` parameter over three separate
  `create_pr`/`review_pr`/`merge_pr` tools — fewer, more capable tools
  reduce selection ambiguity as your tool count grows.

---

## Structured tool errors (14)

Two separate mechanisms, easy to conflate:

**`is_error: true`** is an actual API field on the `tool_result` block. It
tells Claude "this call failed" so text describing a failure isn't
mistaken for a normal answer.

```python
tool_results.append({
    "type": "tool_result",
    "tool_use_id": block.id,
    "content": payload,
    "is_error": True,     # <-- API field
})
```

**`errorCategory` / `isRetryable` / `message`** are *not* API fields —
they're a convention you design, packed as JSON into that same `content`
string. This is the exact vocabulary the exam guide names. The value is
consistency: every tool in your project fails the same shape, so both
Claude and your own logging can reason about failures uniformly instead of
parsing a different ad hoc error string per tool.

```python
{
    "success": False,
    "errorCategory": "rate_limited",   # what KIND of failure
    "isRetryable": True,               # worth trying again?
    "message": "Payment provider is rate limiting requests.",
}
```

`invalid_input` and `not_found` are naturally `isRetryable: False` — the
same call will fail again with the same input. `rate_limited` is
`isRetryable: True` — a transient condition that may clear on its own.

---

## MCP, from the ground up (15, 16)

The gap MCP fills: every tool before this point was a plain Python
function living in the *same process* as your agent loop. MCP is for when
the tool lives somewhere else — a different process, a different machine,
code you didn't write — while Claude still only ever sees the familiar
`tool_use` / `tool_result` shape.

`15_mcp_server.py` is the "somewhere else":

```python
from mcp.server import MCPServer

mcp = MCPServer("demo-tools")

@mcp.tool()
def add_numbers(a: float, b: float) -> str:
    """Add two numbers together and return the sum."""
    return f"{a} + {b} = {a + b}"

mcp.run(transport="stdio")
```

`@mcp.tool()` reads the function's type hints and docstring and *builds
the schema for you*. Compare that to script `08`, where you wrote the
`input_schema` dict by hand — here, schema and implementation are the same
function, so they can't silently drift apart the way our `celsius`/`city`
mismatch did earlier in this conversation.

`16_mcp_raw_client.py` proves the server works with zero Claude
involvement:

```python
async with stdio_client(server_params) as (read_stream, write_stream):
    async with ClientSession(read_stream, write_stream) as session:
        await session.initialize()                      # handshake, required first
        tools_result = await session.list_tools()        # fetch the live schema
        result = await session.call_tool("add_numbers", {"a": 4, "b": 5})
```

`"stdio"` transport means: the client *launches the server as a child
process* and talks to it over stdin/stdout. No network, no ports — the
simplest transport, which is why it's the one to learn first. Production
MCP servers often run over HTTP instead (see the MCP connector notes
below), but the tool-calling mechanics are identical either way.

---

## MCP + Claude together (17)

Same server, unchanged. What's new is the bridge and the runner:

```python
from anthropic.lib.tools.mcp import async_mcp_tool

tools_result = await mcp_session.list_tools()
claude_tools = [async_mcp_tool(tool, mcp_session) for tool in tools_result.tools]

runner = client.beta.messages.tool_runner(
    model="claude-sonnet-5",
    max_tokens=1024,
    tools=claude_tools,
    messages=[{"role": "user", "content": "..."}],
)
final_message = await runner.until_done()
```

`async_mcp_tool` converts an MCP tool into something Tool Runner
understands. **Tool Runner** is the SDK's built-in replacement for the
`while response.stop_reason == "tool_use":` loop you hand-wrote in script
`10` — it calls Claude, notices tool calls, runs them (routing MCP tools
back to the MCP server automatically), sends results back, and repeats
until `until_done()` returns a finished answer.

Worth being honest about the tradeoff: script `10`'s hand-written loop
gives you full control over every step — useful for the certification,
because you understand exactly what's happening at each turn. Tool Runner
trades that visibility for less code. Know both; the exam tests whether
you understand what Tool Runner is doing *underneath*, not just that it
exists.

---

## Remote MCP servers: the other configuration path

Everything in `15`–`17` uses a **local stdio server** — you own the
process, no network involved. Claude's **MCP connector** is a different
mechanism entirely, for servers that are already running somewhere with a
public URL:

```python
response = client.beta.messages.create(
    model="claude-opus-5",
    max_tokens=1000,
    messages=[{"role": "user", "content": "..."}],
    mcp_servers=[{
        "type": "url",
        "url": "https://example-server.modelcontextprotocol.io/sse",
        "name": "example-mcp",
        "authorization_token": "YOUR_TOKEN",
    }],
    tools=[{"type": "mcp_toolset", "mcp_server_name": "example-mcp"}],
    betas=["mcp-client-2025-11-20"],
)
```

Two mental buckets, worth keeping separate for the exam:

| | Local stdio (scripts 15–17) | MCP connector (remote) |
|---|---|---|
| Where the server runs | Subprocess you launch | Already running, public URL |
| Transport | stdin/stdout | HTTP (Streamable HTTP or SSE) |
| Who manages the client | You (`ClientSession`, `stdio_client`) | Anthropic — no client code at all |
| Configuration | N/A | `mcp_servers` + `mcp_toolset`, allowlist/denylist per tool via `configs` |

The connector also supports **`defer_loading`** — don't send a tool's full
description to the model until it's actually needed, paired with the Tool
Search tool, for servers exposing dozens of tools at once. That's the
practical answer to "distributing tools across agents" at scale: not every
agent needs every tool loaded into context on every turn.

---

## Vocabulary check (exam terms mapped to code)

| Exam term | What it is in the scripts |
|---|---|
| "Tool descriptions that don't confuse Claude" | The vague-vs-detailed comparison in `13` |
| "Structured error responses" | `is_error` + the `errorCategory`/`isRetryable`/`message` JSON shape in `14` |
| "Configuring an MCP server" | `15_mcp_server.py`, end to end |
| "MCP Integration" | `16` (raw protocol) and `17` (through Claude) |
| "Distributing tools across agents" | The connector's per-tool `configs` allowlist/denylist, and `defer_loading` for large tool sets |

---

## Small experiments worth running

- In `13`, try a genuinely ambiguous question ("close out order 4471") with
  both tool sets and see if the gap between vague and detailed
  descriptions gets easier to spot than it was with the original question.
- In `14`, change `charge_payment`'s fake logic to always return
  `is_retryable=True` regardless of category, and see whether Claude's
  final answers to Run 1 and Run 2 start sounding the same — a good check
  on whether `isRetryable` is actually doing work.
- In `15`, add a third `@mcp.tool()` function and rerun `16` *without
  touching the client file at all*. The new tool appears in the listed
  tools automatically — that's the "schema can't drift from
  implementation" property in action.
- In `17`, print `claude_tools` before passing it to `tool_runner` and
  compare its shape to the `tools = [...]` list you hand-wrote back in
  script `08`. Same job, automatically generated instead of hand-typed.

---

## Where this goes next

Two Domain 1 loose ends are still open (parallel subagents, model-driven
task decomposition), and Domain 2 itself has more: `strict: true` for
guaranteed schema conformance, the Tool Search tool for servers with
dozens of tools, and OAuth for authenticated remote MCP servers. After
that, Domain 3 (Claude Code Configuration & Workflows, 20%) moves out of
the API entirely and into `CLAUDE.md`, `.claude/rules/`, and custom
skills — the terrain you're sitting in right now, in Cowork.

Say which one, and we'll build it the same way.

---

Sources: [Handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls) · [Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) · [MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector) · [MCP quickstart (server)](https://modelcontextprotocol.io/quickstart/server)
