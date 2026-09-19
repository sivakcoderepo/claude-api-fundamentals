"""
18_strict_tool_use.py -- Domain 2: guaranteed schema conformance.

Every script so far TRUSTED that Claude's tool_use.input would match the
schema. Usually it does. But nothing forces it to -- Claude might send
"2" (a string) instead of 2 (a number), or skip an optional-looking field
your code actually needed. `strict: true` closes that gap: the API
constrains Claude's token generation so the output CANNOT violate your
schema, using a technique called grammar-constrained sampling.

Run it:   python 18_strict_tool_use.py
"""

import json

import anthropic

client = anthropic.Anthropic()

tools = [
    {
        "name": "book_flight",
        "description": "Book a flight for a given number of passengers.",
        "strict": True,                     # <-- the only new thing here
        "input_schema": {
            "type": "object",
            "properties": {
                "destination": {"type": "string"},
                "passengers": {"type": "integer"},
                "cabin_class": {
                    "type": "string",
                    "enum": ["economy", "premium_economy", "business", "first"],
                },
            },
            "required": ["destination", "passengers", "cabin_class"],
            # strict mode requires this: no fields beyond the ones you named
            "additionalProperties": False,
        },
    }
]

response = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=500,
    tools=tools,
    messages=[
        {"role": "user", "content": "Book two people flying to Tokyo in business class."}
    ],
)

tool_use = next(b for b in response.content if b.type == "tool_use")
print("Claude called:", tool_use.name)
print("Raw input:", json.dumps(tool_use.input))
print()

# ---------------------------------------------------------------------------
# THE GUARANTEE strict mode gives you: passengers is ALWAYS a real int, never
# the string "2". cabin_class is ALWAYS one of your four enum values, never
# a free-form guess like "biz". No validate-then-retry loop needed -- this
# is exactly why the docs frame it as "no need to validate and retry tool
# calls." Prove the type is what you expect:
# ---------------------------------------------------------------------------
passengers = tool_use.input["passengers"]
print("type of passengers:", type(passengers).__name__, "-- value:", passengers)
assert isinstance(passengers, int), "strict mode promised this would be an int"

cabin_class = tool_use.input["cabin_class"]
print("type of cabin_class:", type(cabin_class).__name__, "-- value:", cabin_class)
assert cabin_class in ("economy", "premium_economy", "business", "first")

print()
print("Both assertions passed -- strict mode did its job.")

# ---------------------------------------------------------------------------
# Two requirements worth remembering for the exam:
#
# 1. strict mode needs "additionalProperties": False on your input_schema
#    object (and on any nested objects). Without it, the request is still
#    valid, but you lose part of the guarantee -- Claude could technically
#    add fields you never declared.
#
# 2. Not every tool supports it. The computer-use and browser-use toolset
#    entries reject strict: true outright with a 400 error. Custom tools
#    like this one are the normal use case.
#
# When to reach for it: complex, nested schemas; anything feeding a
# downstream system that will crash on a wrong type (payment processors,
# database inserts); or anywhere you've been writing manual
# "if not isinstance(x, int): retry" validation code. strict mode replaces
# that whole category of defensive code with a guarantee at the API level.
# ---------------------------------------------------------------------------
