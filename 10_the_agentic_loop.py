"""
10_the_agentic_loop.py -- What makes it an AGENT instead of a chatbot.

Script 09 hardcoded exactly two turns: ask, then answer. That works because
we already knew the question needed exactly one tool call. Real questions
don't announce that in advance -- Claude might need to call a tool, look at
the result, decide it needs ANOTHER tool, and so on.

The fix is almost embarrassingly simple: put the "ask -> maybe tool -> repeat"
logic in a while loop, and keep going as long as stop_reason is "tool_use".
Stop when it's anything else (normally "end_turn").

THIS while loop is, structurally, what "an agent" means in the exam's
vocabulary. Multi-agent systems are built from many of these loops talking
to each other. Get this one right and the rest of Domain 1 is composition.

Run it:   python 10_the_agentic_loop.py
"""

import json

import anthropic

client = anthropic.Anthropic()

# Two tools this time, so Claude might need BOTH to answer one question.
tools = [
    {
        "name": "get_weather",
        "description": "Get the current weather for a given city.",
        "input_schema": {
            "type": "object",
            "properties": {"location": {"type": "string"}},
            "required": ["location"],
        },
    },
    {
        "name": "convert_celsius_to_fahrenheit",
        "description": "Convert a Celsius temperature to Fahrenheit.",
        "input_schema": {
            "type": "object",
            "properties": {"celsius": {"type": "number"}},
            "required": ["celsius"],
        },
    },
]


def get_weather(location):
    # Fake data on purpose -- the point is the loop, not real weather.
    return json.dumps({"location": location, "celsius": 15, "conditions": "cloudy"})


def convert_celsius_to_fahrenheit(celsius):
    return json.dumps({"fahrenheit": round(celsius * 9 / 5 + 32, 1)})


# A lookup table from tool name -> the real Python function that does it.
# This is how you scale to many tools without a giant if/elif ladder.
TOOL_FUNCTIONS = {
    "get_weather": get_weather,
    "convert_celsius_to_fahrenheit": convert_celsius_to_fahrenheit,
}


def run_agent(user_message, max_iterations=6):
    """
    THE AGENTIC LOOP.

    Keeps calling Claude and running whatever tools it asks for, until
    Claude stops asking (stop_reason != "tool_use") or we hit a safety
    ceiling. That ceiling matters: without it, a confused model or a buggy
    tool can loop forever and burn your API budget. Real agent frameworks
    always have some version of max_iterations.
    """
    messages = [{"role": "user", "content": user_message}]

    for iteration in range(1, max_iterations + 1):
        print(f"\n--- iteration {iteration} ---")

        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=1024,
            tools=tools,
            messages=messages,
        )

        print("stop_reason:", response.stop_reason)

        # Whatever Claude said/did this turn goes into the transcript,
        # in full, exactly as returned -- whether it's text, a tool call,
        # or (commonly) both at once.
        messages.append({"role": "assistant", "content": response.content})

        # ---- THE EXIT CONDITION ----------------------------------------
        # If Claude didn't ask for a tool, it's done. Stop looping.
        if response.stop_reason != "tool_use":
            final_text = "".join(
                b.text for b in response.content if b.type == "text"
            )
            return final_text

        # ---- Otherwise: run every tool Claude asked for this turn -------
        # A single turn can request MORE THAN ONE tool call at once
        # (parallel tool use). Loop over all of them, not just the first.
        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue

            print(f"  calling {block.name}({block.input})")
            func = TOOL_FUNCTIONS[block.name]     # look up the real function
            output = func(**block.input)          # run it
            print(f"  -> {output}")

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,   # tags this result to that request
                "content": output,
            })

        # All results from this turn go back as ONE user message.
        messages.append({"role": "user", "content": tool_results})

    return "Gave up after too many iterations -- check for a loop bug."


# ---------------------------------------------------------------------------
# This question needs BOTH tools, in sequence: get the weather, then
# convert the result. Claude has to plan that chain itself -- we never
# told it to call convert_celsius_to_fahrenheit after get_weather.
# ---------------------------------------------------------------------------
answer = run_agent(
    "What's the weather in San Francisco, in Fahrenheit?"
)

print()
print("=" * 60)
print("FINAL ANSWER")
print("=" * 60)
print(answer)

# ---------------------------------------------------------------------------
# Run this and count the iterations. You should see 2 or 3 -- one call per
# tool, plus the final text-only turn. That number isn't fixed by your code;
# it's a decision Claude makes each round based on what it still needs.
# That's the difference between "a script" and "an agent": the control flow
# lives partly in the model, not entirely in your source code.
# ---------------------------------------------------------------------------
