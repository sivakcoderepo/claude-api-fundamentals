"""
19_tool_search.py -- Domain 2: scaling past 10-50 tools without wrecking
selection accuracy.

Every script so far sent EVERY tool's full definition to Claude on every
request. Fine for 2-3 tools. But the docs are blunt about what happens as
that number grows: "Claude's ability to pick the right tool degrades once
you exceed 30-50 available tools," and a realistic multi-service setup
can burn ~55k tokens on definitions before Claude does any work at all.

The tool search tool fixes this: Claude starts with almost nothing loaded,
SEARCHES your tool catalog by name/description, and only the 3-5 tools it
actually finds get expanded into full definitions. This script has just
two real tools, so you won't see the token savings -- but you WILL see the
exact mechanical shape: a search call, a result, THEN the real tool call.
Learn the shape here; the payoff shows up once your tool count is real.

Run it:   python 19_tool_search.py
"""

import json

import anthropic

client = anthropic.Anthropic()

tools = [
    # The tool search tool itself -- a SERVER tool (Anthropic runs the
    # search), never gets defer_loading, and must be present un-deferred.
    {"type": "tool_search_tool_regex_20251119", "name": "tool_search_tool_regex"},

    {
        "name": "get_weather",
        "description": "Get the weather at a specific location",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {"type": "string"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
            },
            "required": ["location"],
        },
        "defer_loading": True,     # <-- NOT sent to Claude's context up front
    },
    {
        "name": "search_files",
        "description": "Search through files in the workspace",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "file_types": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["query"],
        },
        "defer_loading": True,
    },
]

messages = [{"role": "user", "content": "What is the weather in San Francisco?"}]

response = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=2048,
    tools=tools,
    messages=messages,
)

print("stop_reason:", response.stop_reason)
print()

# ---------------------------------------------------------------------------
# Walk the blocks and name what each one is. Expect to see, in order:
#   text                       -- optional commentary
#   server_tool_use            -- Claude searching ("weather")
#   tool_search_tool_result    -- the search result: which tools matched
#   tool_use                   -- Claude calling the DISCOVERED get_weather
# ---------------------------------------------------------------------------
for block in response.content:
    if block.type == "text":
        print("[text]", block.text)
    elif block.type == "server_tool_use":
        print(f"[server_tool_use] Claude searched with: {json.dumps(block.input)}")
    elif block.type == "tool_search_tool_result":
        refs = block.content.tool_references
        found = [r.tool_name for r in refs]
        print(f"[tool_search_tool_result] discovered tools: {found}")
    elif block.type == "tool_use":
        print(f"[tool_use] Claude called {block.name}({json.dumps(block.input)})")

# ---------------------------------------------------------------------------
# Continuing the conversation: append Claude's turn UNCHANGED, then send a
# tool_result ONLY for the real tool_use block. Do NOT send a tool_result
# for the server_tool_use ("srvtoolu_...") id -- that search already ran
# and resolved server-side. Sending one back is a 400 error.
# ---------------------------------------------------------------------------
messages.append({"role": "assistant", "content": response.content})

tool_use_block = next((b for b in response.content if b.type == "tool_use"), None)

if tool_use_block:
    fake_weather = "15 degrees Celsius, partly cloudy"
    messages.append({
        "role": "user",
        "content": [
            {
                "type": "tool_result",
                "tool_use_id": tool_use_block.id,
                "content": fake_weather,
            }
        ],
    })

    followup = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=1024,
        tools=tools,          # same tools array -- search tool + all deferred defs
        messages=messages,
    )
    print()
    print("Final answer:", "".join(b.text for b in followup.content if b.type == "text"))
else:
    print("\nClaude answered directly without discovering a tool this run.")

# ---------------------------------------------------------------------------
# WHEN TO REACH FOR THIS, per the docs' own thresholds:
#   - 10+ tools available
#   - tool definitions eating more than ~10k tokens
#   - selection accuracy visibly dropping as the toolset grows
#   - aggregating several MCP servers (200+ tools combined)
#
# Below that, plain tool_choice="auto" (everything from script 08 onward)
# is simpler and just as reliable -- tool search is a scaling tool, not a
# default you reach for on a 2-tool script like this one. This script
# exists so the MECHANICS are familiar before you actually need the scale.
# ---------------------------------------------------------------------------
