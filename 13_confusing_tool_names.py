"""
13_confusing_tool_names.py -- Domain 2: writing tool descriptions Claude
won't confuse.

Anthropic's own guidance (Define tools docs): "Provide extremely detailed
descriptions. This is by far the most important factor in tool performance."
This script proves that claim rather than just asserting it -- same two
similar-sounding tools, once with lazy one-line descriptions, once with
detailed ones, same question both times. Watch whether Claude picks
correctly.

Run it:   python 13_confusing_tool_names.py
"""

import json

import anthropic

client = anthropic.Anthropic()

QUESTION = "Cancel order #4471 and let the customer know we're processing a refund."


# ---------------------------------------------------------------------------
# ROUND 1: Two tools that sound almost identical. Lazy, one-line
# descriptions -- exactly the "poor" style the docs warn against.
# ---------------------------------------------------------------------------
vague_tools = [
    {
        "name": "update_order",
        "description": "Updates an order.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "status": {"type": "string"},
            },
            "required": ["order_id", "status"],
        },
    },
    {
        "name": "cancel_order",
        "description": "Cancels an order.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
        },
    },
]


# ---------------------------------------------------------------------------
# ROUND 2: Same two capabilities, but described the way the docs recommend --
# what it does, WHEN to use it (and when not to), what each parameter means,
# and any caveats. Notice these are genuinely 3-4+ sentences, not one line.
# ---------------------------------------------------------------------------
detailed_tools = [
    {
        "name": "update_order",
        "description": (
            "Change a mutable field on an EXISTING, still-active order -- for "
            "example updating the shipping address, the status to "
            "'processing' or 'shipped', or the quantity of an item. Do NOT "
            "use this to cancel an order; use cancel_order for that instead, "
            "since cancellation has separate refund and inventory-release "
            "logic that this tool does not run. The 'status' field accepts "
            "'pending', 'processing', or 'shipped' -- never 'cancelled'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "The order ID, formatted like '#4471'.",
                },
                "status": {
                    "type": "string",
                    "description": "One of: pending, processing, shipped.",
                },
            },
            "required": ["order_id", "status"],
        },
    },
    {
        "name": "cancel_order",
        "description": (
            "Permanently cancel an order and automatically trigger a refund "
            "to the customer's original payment method, plus release any "
            "reserved inventory back to stock. Use this whenever the user "
            "asks to cancel an order, stop an order, or refund an order -- "
            "this single tool handles the whole cancel+refund flow, so you "
            "do not need to call update_order afterward. This action cannot "
            "be undone once called."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "The order ID to cancel, formatted like '#4471'.",
                }
            },
            "required": ["order_id"],
        },
    },
]


def ask(tools, label):
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=500,
        tools=tools,
        messages=[{"role": "user", "content": QUESTION}],
    )
    print("-" * 60)
    print(label)
    print("-" * 60)
    print("stop_reason:", response.stop_reason)
    for block in response.content:
        if block.type == "tool_use":
            print("Claude called:", block.name, json.dumps(block.input))
        elif block.type == "text":
            print("Claude said:", block.text[:200])
    print()


ask(vague_tools, "ROUND 1: vague, one-line descriptions")
ask(detailed_tools, "ROUND 2: detailed, docs-recommended descriptions")

# ---------------------------------------------------------------------------
# WHAT TO LOOK FOR:
#
# The question explicitly says "cancel" AND mentions a refund, so a good
# outcome is Claude calling cancel_order(order_id="#4471"). With the vague
# descriptions, "Updates an order" and "Cancels an order" barely differ in
# information content -- Claude has almost nothing to go on besides the tool
# NAMES, and on harder/more ambiguous questions than this one, name-guessing
# starts failing. With the detailed descriptions, the "when to use / when
# NOT to use" language in cancel_order explicitly rules out update_order for
# this exact scenario -- that's not an accident, it's the technique.
#
# This demo uses an easy question on purpose, so the difference may not
# show up every run -- Claude is generally good even with weak descriptions.
# The unreliability shows up on genuinely ambiguous requests or when you
# have 10+ similarly-named tools instead of 2. The lesson isn't "vague
# descriptions always fail" -- it's "detailed descriptions remove the
# guesswork entirely, which matters more as your tool count grows."
# ---------------------------------------------------------------------------
