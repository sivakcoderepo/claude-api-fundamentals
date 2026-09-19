"""
09_the_round_trip.py -- Actually answering the question.

Script 08 ended with Claude stuck, waiting for an answer to a tool call it
made but couldn't run itself. This script closes the loop: run the tool for
real, hand the result back, let Claude finish the job.

This round trip -- ask, request-a-tool, run-it, report-back, answer -- is
THE fundamental unit of agentic architecture. Every "agent" you'll ever
build is this pattern, repeated.

Run it:   python 09_the_round_trip.py
"""

import json

import anthropic

client = anthropic.Anthropic()

tools = [
    {
        "name": "get_weather",
        "description": "Get the current weather for a given location.",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {"type": "string", "description": "City and state"}
            },
            "required": ["location"],
        },
    }
]


def get_weather(location):
    """
    A FAKE tool. In a real project this would call a weather API.
    The point of this script is the round trip, not the weather.
    """
    return f"15 degrees Celsius, partly cloudy in {location}"


# conversation is a growing list, exactly like script 04's chatbot.
# Tool use is just a special kind of turn inside that same list.
messages = [{"role": "user", "content": "What's the weather in San Francisco?"}]

# ---------------------------------------------------------------------------
# TURN 1: Ask. Claude responds with a tool_use request (same as script 08).
# ---------------------------------------------------------------------------
response = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=1024,
    tools=tools,
    messages=messages,
)

print("Turn 1 stop_reason:", response.stop_reason)

# Find the tool_use block. There's exactly one here, but responses CAN mix
# a text block and a tool_use block together -- this is why we search for
# it by type instead of assuming block[0].
tool_use_block = next(b for b in response.content if b.type == "tool_use")
print("Claude wants to call:", tool_use_block.name,
      "with", json.dumps(tool_use_block.input))

# ---------------------------------------------------------------------------
# TURN 1.5: Append Claude's FULL response (not just the tool call) as an
# assistant turn. This matters -- response.content is the exact list of
# blocks Claude produced, and the API expects it back unmodified.
# ---------------------------------------------------------------------------
messages.append({"role": "assistant", "content": response.content})

# ---------------------------------------------------------------------------
# Run the real tool. YOUR code, not Claude's. This is where the actual
# weather lookup / database query / API call happens.
# ---------------------------------------------------------------------------
result = get_weather(**tool_use_block.input)
print("Tool actually returned:", result)

# ---------------------------------------------------------------------------
# TURN 2: Send the result back as a "tool_result" block, tagged with the
# SAME tool_use_id Claude gave us. That id is how Claude matches the answer
# to the question -- crucial once there's more than one tool call in play.
#
# Note the role: "user". Tool results are sent AS IF the user said them.
# There is no "tool" role in the Messages API.
# ---------------------------------------------------------------------------
messages.append({
    "role": "user",
    "content": [
        {
            "type": "tool_result",
            "tool_use_id": tool_use_block.id,   # <-- must match exactly
            "content": result,
        }
    ],
})

followup = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=1024,
    tools=tools,
    messages=messages,
)

print("Turn 2 stop_reason:", followup.stop_reason)
print()
final_text = next(b for b in followup.content if b.type == "text")
print("Claude's final answer:", final_text.text)

# ---------------------------------------------------------------------------
# Print the whole transcript so you can SEE the shape of it. This exact
# shape -- user, assistant(tool_use), user(tool_result), assistant(text) --
# is what "an agent turn" looks like on the wire. Recognize it on sight;
# the exam will describe it in prose and expect you to know what it is.
# ---------------------------------------------------------------------------
print()
print("=" * 60)
print("FULL TRANSCRIPT SHAPE")
print("=" * 60)
for i, m in enumerate(messages):
    content = m["content"]
    if isinstance(content, str):
        shape = f"text: {content[:40]!r}"
    else:
        shape = ", ".join(
            b.type if hasattr(b, "type") else b["type"] for b in content
        )
    print(f"[{i}] role={m['role']:<9} content=({shape})")
