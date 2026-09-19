"""
11_session_state.py -- What "session state management" actually means.

That phrase sounds abstract in the exam guide. In code it's boring and
concrete: your `messages` list, plus a handful of plain Python variables
sitting alongside it, tracking things Claude itself doesn't remember.

This script builds a tiny multi-turn agent with THREE kinds of state living
side by side, so you can see them as separate things instead of one blur:

  1. Conversation state  -- the messages list (what was said)
  2. Application state   -- a dict outside the conversation (what is TRUE
                             right now in your system, e.g. a shopping cart)
  3. Budget / safety state -- counters that stop things running away

Run it:   python 11_session_state.py
"""

import anthropic

client = anthropic.Anthropic()

tools = [
    {
        "name": "add_to_cart",
        "description": "Add an item to the user's shopping cart.",
        "input_schema": {
            "type": "object",
            "properties": {
                "item": {"type": "string"},
                "price_usd": {"type": "number"},
            },
            "required": ["item", "price_usd"],
        },
    },
    {
        "name": "get_cart_total",
        "description": "Get the current total cost of everything in the cart.",
        "input_schema": {"type": "object", "properties": {}},
    },
]


class Session:
    """
    Everything one conversation needs to remember, grouped in one place.
    In a real app this might be a row in a database keyed by session id --
    a user closes their laptop and comes back tomorrow, and the cart should
    still be there. That's the whole reason "session state" is its own
    exam topic: conversation history alone isn't enough to rebuild it.
    """

    def __init__(self):
        # 1. CONVERSATION STATE -- what Claude needs to keep talking sensibly
        self.messages = []

        # 2. APPLICATION STATE -- ground truth that lives OUTSIDE the chat.
        # Claude never sees this dict directly. It only sees it through
        # tool results. This separation matters: application state must
        # stay correct even if the conversation is summarized, truncated,
        # or Claude "forgets" something it said three turns ago.
        self.cart = []

        # 3. BUDGET STATE -- guards against runaway loops and cost blowouts.
        self.total_tool_calls = 0
        self.total_input_tokens = 0
        self.total_output_tokens = 0


def add_to_cart(session, item, price_usd):
    session.cart.append({"item": item, "price_usd": price_usd})
    return f"Added {item} (${price_usd:.2f}). Cart now has {len(session.cart)} item(s)."


def get_cart_total(session):
    total = sum(entry["price_usd"] for entry in session.cart)
    return f"${total:.2f}"


TOOL_FUNCTIONS = {
    "add_to_cart": add_to_cart,
    "get_cart_total": get_cart_total,
}


def run_turn(session, user_message, max_iterations=6):
    """One user message in, one final Claude answer out -- but along the
    way, session state gets updated, not just the message list."""
    session.messages.append({"role": "user", "content": user_message})

    for _ in range(max_iterations):
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=1024,
            tools=tools,
            messages=session.messages,
        )

        # Track budget state every single turn, tool call or not.
        session.total_input_tokens += response.usage.input_tokens
        session.total_output_tokens += response.usage.output_tokens

        session.messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")

        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            session.total_tool_calls += 1        # budget state
            func = TOOL_FUNCTIONS[block.name]
            output = func(session, **block.input)  # app state changes HERE
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": output,
            })

        session.messages.append({"role": "user", "content": tool_results})

    return "Stopped: too many iterations."


# ---------------------------------------------------------------------------
# Simulate a two-turn conversation, like a user who comes back a moment
# later. Same session object both times -- that's what makes it "the same
# session" instead of two unrelated requests.
# ---------------------------------------------------------------------------
session = Session()

print("Turn 1:")
print(run_turn(session, "Add a $12 coffee mug to my cart."))

print("\nTurn 2:")
print(run_turn(session, "Now add a $25 t-shirt, and tell me my total."))

# ---------------------------------------------------------------------------
# Inspect state that has NOTHING to do with what Claude said. This is the
# point: app state and conversation state can be checked independently.
# ---------------------------------------------------------------------------
print()
print("=" * 60)
print("SESSION STATE (not visible to Claude directly)")
print("=" * 60)
print("cart contents   :", session.cart)
print("cart total       : $" + f"{sum(i['price_usd'] for i in session.cart):.2f}")
print("messages stored  :", len(session.messages))
print("tool calls made  :", session.total_tool_calls)
print("input tokens used:", session.total_input_tokens)
print("output tokens used:", session.total_output_tokens)

# ---------------------------------------------------------------------------
# Try this: change max_iterations=6 to max_iterations=1 and rerun. Turn 2
# needs two tool calls (add, then get_total) plus a final text turn --
# three iterations. Watch it get cut off with "Stopped: too many
# iterations." That failure mode -- a safety ceiling firing too early -- is
# exactly the kind of tradeoff the exam calls "reliability."
# ---------------------------------------------------------------------------
