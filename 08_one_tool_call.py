"""
08_one_tool_call.py -- The "Hello, World!" of agentic architecture.

Domain 1 of the exam (Agentic Architecture & Orchestration) is 27% of the
exam -- the single biggest chunk. Everything in that domain is built on top
of ONE idea: Claude can ask YOU to run a function, instead of just talking.

This script shows the smallest possible version of that. No loop yet, no
error handling. Just: define a tool, ask a question that needs it, watch
Claude ask for it instead of answering.

Run it:   python 08_one_tool_call.py
"""

import json

import anthropic

client = anthropic.Anthropic()

# ---------------------------------------------------------------------------
# STEP 1: Describe a tool.
#
# This is NOT real code Claude can run. It's a spec sheet -- a dictionary
# telling Claude "here is a function that exists, here is its name, here is
# what it needs as input." Claude reads this like a menu. It picks an item
# off the menu; it doesn't cook the food.
# ---------------------------------------------------------------------------
tools = [
    {
        "name": "get_weather",
        "description": "Get the current weather for a given location.",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City and state, e.g. San Francisco, CA",
                }
            },
            "required": ["location"],
        },
    }
]

# ---------------------------------------------------------------------------
# STEP 2: Ask a question that can only be answered by using the tool.
# Claude has no live weather data. It cannot know today's temperature from
# training alone -- so with a weather tool available, it should reach for it.
# ---------------------------------------------------------------------------
messages = [{"role": "user", "content": "What's the weather in San Francisco?"}]

response = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=1024,
    tools=tools,             # <-- the menu goes here
    messages=messages,
)

# ---------------------------------------------------------------------------
# STEP 3: Look at what came back. This is the part that surprises people.
#
# Claude does NOT answer the question. It does NOT run get_weather (it
# CAN'T -- it has no hands). Instead, response.stop_reason is "tool_use",
# and response.content contains a request: "please run get_weather for me,
# with this input."
# ---------------------------------------------------------------------------
print("stop_reason:", response.stop_reason)
print()

for block in response.content:
    print("block type:", block.type)
    if block.type == "tool_use":
        print("  tool requested :", block.name)
        print("  arguments      :", json.dumps(block.input))
        print("  tool_use id    :", block.id)

# ---------------------------------------------------------------------------
# THE POINT: Claude never touches the real world. It only ever produces a
# structured REQUEST to touch the real world. Somebody else -- your Python
# code -- has to actually run get_weather() and report back. That's the
# next script.
#
# If you don't provide a way for Claude to see the result, the conversation
# just... stops here. Claude is waiting for an answer that will never come.
# ---------------------------------------------------------------------------
