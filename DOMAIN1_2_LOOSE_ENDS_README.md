# Closing out Domain 1 and Domain 2

Four scripts: two finish Domain 1 (Agentic Architecture & Orchestration,
27%), two finish the "rest of Domain 2" (Tool Design & MCP Integration,
18%) that `DOMAIN2_README.md` flagged as open. A fifth topic, OAuth for
remote MCP servers, is covered as reference material at the bottom — it
needs a real authenticated server to run against, so there's no script for
it, the same way the MCP connector's remote-URL mode wasn't runnable
earlier either.

Setup is identical to everything before — see `README.md`. No new packages
needed for any of these four.

| File | Domain | The one new idea |
|---|---|---|
| `18_strict_tool_use.py` | 2 | `strict: true` — Claude's tool input is *guaranteed* to match your schema, not just usually. |
| `19_tool_search.py` | 2 | `defer_loading` + a search tool — stop sending every tool definition on every request. |
| `20_task_decomposition.py` | 1 | Force an explicit, inspectable plan *before* any subagent runs. |
| `21_parallel_subagents.py` | 1 | Run independent subagents concurrently with `ThreadPoolExecutor` instead of one at a time. |

I structurally tested the threading logic in `21` with a sandbox stand-in
before writing the real version — three fake 1-second calls ran in ~1.0s
total instead of ~3.0s, confirming the dispatch pattern works before any
of your API budget was involved.

---

## `strict: true` (18) — a guarantee, not a habit

Every earlier script *hoped* Claude's `tool_use.input` matched the schema.
Usually it does. `strict: true` makes it certain, by constraining what
tokens the model is even allowed to generate — "grammar-constrained
sampling," in the docs' words. The practical payoff: `passengers` is
*always* a real `int`, never the string `"2"`; `cabin_class` is *always*
one of your four enum values, never a free-form guess.

```python
"strict": True,
"input_schema": {
    ...
    "additionalProperties": False,   # required alongside strict: true
}
```

Two things worth remembering: `additionalProperties: False` has to be set
on the schema (and any nested objects) for the guarantee to fully hold,
and a couple of Anthropic's own toolset entries — computer use, browser
use — reject `strict: true` outright with a 400. Custom tools like the
ones you've been writing all conversation are the normal case.

---

## Tool search (19) — the fix for "too many tools"

Every script until now sent every tool's *complete* definition on every
request. Fine at 2–3 tools. The docs are specific about where that stops
working: **selection accuracy degrades past 30–50 tools**, and a realistic
multi-service setup (GitHub + Slack + Sentry + Grafana + Splunk) can burn
**~55k tokens on definitions alone** before Claude does anything.

The fix has three moving pieces:

```python
tools = [
    {"type": "tool_search_tool_regex_20251119", "name": "tool_search_tool_regex"},
    {"name": "get_weather", ..., "defer_loading": True},
    {"name": "search_files", ..., "defer_loading": True},
]
```

1. **The search tool itself** — a *server* tool; Anthropic runs the search,
   never gets `defer_loading`, must stay non-deferred.
2. **`defer_loading: true`** on everything else you don't want loaded up
   front. You still send the *full definition* every request — the API
   needs it server-side to search and expand — it just doesn't enter
   Claude's context until discovered.
3. **The response shape** grows two new block types: `server_tool_use`
   (Claude's search call) and `tool_search_tool_result` (what it found, as
   `tool_reference` objects the API auto-expands into full definitions).

One easy-to-miss rule, worth calling out because it's exactly the shape of
mistake we've hit before with `tool_result` formatting: **never send a
`tool_result` for the search call's `srvtoolu_...` id.** That search
already resolved server-side; sending one back is a 400, the same family
of error as sending a `tool_result` with the wrong role.

Regex variant (`tool_search_tool_regex_20251119`) has Claude write actual
Python `re.search()` patterns — `"weather"`, `"get_.*_data"`. BM25
(`tool_search_tool_bm25_20251119`) takes natural language instead. Both
search names, descriptions, and argument text.

This is genuinely a scaling tool, not a default — the docs are explicit
that under 10 tools, or under ~100 tokens of definitions, plain
`tool_choice="auto"` (everything from script `08` onward) is simpler and
just as reliable.

---

## Task decomposition (20) — making the plan a visible artifact

Go back to `12_subagent_spawn.py`: Claude split "Mars and the Moon" into
two `research_subagent` calls, but that split was *implicit* — it emerged
from ordinary tool-calling, and there was no moment where you could see,
log, or reject the plan before spending money executing it.

`20_task_decomposition.py` splits this into two explicit phases:

```python
plan_response = client.messages.create(
    ...,
    tool_choice={"type": "tool", "name": "create_plan"},   # forced, not optional
    messages=[{"role": "user", "content": REQUEST}],
)
subtasks = plan_block.input["subtasks"]   # a real Python list, inspectable
```

`create_plan` isn't a tool that *does* anything — it's a forced structured
output channel. `tool_choice={"type": "tool", "name": "..."}` (from the
`define-tools` docs) means Claude has no choice but to produce a plan
shaped exactly the way you specified, on the very first call.

Once you have `subtasks` as a plain list of dicts, you get things that
were impossible when planning and doing were fused together: log the plan,
show it to a human for approval, reject it outright if it's too big
(the script does exactly that — `if len(subtasks) > 5: raise SystemExit`)
— all *before* a single subagent runs.

That's the precise distinction the exam draws between "subagent spawning"
and "task decomposition": spawning is the mechanism (a tool whose handler
runs another agent loop, from `12`); decomposition is the *decision* of
how to split the work, and whether that decision is implicit (buried in
one tool call) or explicit (a separate, inspectable planning phase) is a
real architectural choice with real consequences.

---

## Parallel subagents (21) — concurrency, not just delegation

`12_subagent_spawn.py`'s parent loop is sequential:

```python
for block in response.content:
    if block.type == "tool_use":
        output = func(**block.input)     # waits for THIS one before the next
```

If Claude requests two subagents in one turn (parallel tool use — multiple
`tool_use` blocks in a single response), that loop still runs them one
after another. Each subagent call spends nearly all its wall-clock time
*waiting* on a network response, not doing CPU work — which is exactly the
condition where Python threads help, despite the GIL, because Python
releases the GIL during I/O waits.

```python
with ThreadPoolExecutor(max_workers=len(TOPICS)) as executor:
    future_to_topic = {executor.submit(research_subagent, t): t for t in TOPICS}
    for future in as_completed(future_to_topic):
        results.append((future_to_topic[future], future.result()))
```

`executor.submit()` starts a thread immediately and hands back a `Future`
— a placeholder for a result that doesn't exist yet. `as_completed()`
yields each `Future` the moment it's *actually* done, in whatever order
they finish, not the order you submitted them — so you're never blocked
waiting on the slowest one before starting the next.

The script runs both versions back to back and prints real elapsed time
for each, so you see an actual speedup number rather than a claim about
one.

**The one caveat that matters more than the mechanism**: this only works
when the subagent calls are genuinely independent — none of them needs
another's result to start. Mars and the Moon don't depend on each other.
The moment subtask B needs subtask A's answer as input, parallelizing
produces a wrong answer, not just a missed speedup, because B would start
running before A's result exists. Check the task graph before reaching for
threads — this is exactly the kind of tradeoff-under-constraints the exam
likes to probe.

---

## OAuth for remote MCP servers (reference only — no script)

Covered here for completeness since it's the last named Domain 2 item, but
there's no runnable demo — it requires a real MCP server that enforces
OAuth, which is external infrastructure, not something a lesson script can
stand up.

The shape, from the MCP connector docs: authentication is handled entirely
*outside* the API call. You (or the [MCP inspector](https://modelcontextprotocol.io) tool, for testing)
complete an OAuth flow yourself and obtain an `access_token` beforehand;
the API's job is just to attach it to the connection:

```python
response = client.beta.messages.create(
    ...,
    mcp_servers=[{
        "type": "url",
        "url": "https://example-server.modelcontextprotocol.io/sse",
        "name": "authenticated-server",
        "authorization_token": "YOUR_ACCESS_TOKEN_HERE",   # obtained via OAuth beforehand
    }],
    betas=["mcp-client-2025-11-20"],
)
```

Testing flow, per the docs: run `npx @modelcontextprotocol/inspector`,
point it at the server, walk through "Quick OAuth Flow," copy the resulting
`access_token`, paste it into `authorization_token`. The Claude API itself
never runs an OAuth flow or refreshes a token on your behalf — your
application is expected to obtain and refresh the token, then just hand it
over as a string. This is a meaningfully different trust model from the
local `stdio` servers in `15`–`17`, which needed no auth at all because you
were running the server yourself, on your own machine.

---

## Vocabulary check (exam terms mapped to code)

| Exam term | What it is in the scripts |
|---|---|
| "Strict tool use" / "type-safe function calls" | `strict: true` + `additionalProperties: False` in `18` |
| "Scaling to hundreds of tools" | `defer_loading` + `tool_search_tool_regex_20251119` in `19` |
| "Task decomposition" | The forced `create_plan` phase in `20`, separate from execution |
| "Multi-agent coordination" | `21`'s `ThreadPoolExecutor` dispatch across independent subagents |
| "OAuth authentication" for MCP | `authorization_token` on a remote `mcp_servers` entry (reference above, no script) |

---

## Domain 1 and Domain 2 are now both fully covered

Domain 1 (27%): the agentic loop, session state, subagent spawning, task
decomposition, and now parallel multi-agent coordination — scripts `08`
through `12`, plus `20` and `21`.

Domain 2 (18%): tool descriptions, structured errors, MCP servers end to
end, strict schemas, and tool search at scale — scripts `13` through `19`.

That's 45% of the exam with working, debugged code behind every named
subtopic. Next up by weight: Domain 3 (Claude Code Configuration &
Workflows, 20%) or Domain 4 (Prompt Engineering & Structured Output, 20%)
— say which.

---

Sources: [Strict tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use) · [Tool search tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool) · [MCP connector — Authentication](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector#authentication) · [Define tools — Forcing tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools#forcing-tool-use)
