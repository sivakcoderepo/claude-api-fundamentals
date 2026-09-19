"""
12_subagent_spawn.py -- What a "subagent" actually is under the hood.

Strip away the fancy name and a subagent is just this: your MAIN agentic
loop, when it needs help, calls a FUNCTION -- and that function happens to
contain its OWN separate agentic loop (its own Claude client call, its own
messages list, its own tools). From the outside, it looks like a tool call.
From the inside, it's a whole independent conversation.

Why bother, instead of one giant loop with every tool available?
  - Task decomposition: break "write a report" into "research" + "write",
    each with its own focused toolset and system prompt.
  - Context isolation: the researcher's messy back-and-forth with a search
    tool never clutters the main conversation. The parent only sees the
    researcher's FINAL summary.
  - Specialization: give the subagent a narrow, precise system prompt
    instead of one giant prompt trying to do everything at once.

Run it:   python 12_subagent_spawn.py
"""

import anthropic

client = anthropic.Anthropic()


def research_subagent(topic):
    """
    A SUBAGENT: a complete, self-contained agentic loop of its own.

    Notice it has its own tools (just one, made up for this demo), its own
    system prompt, and its own messages list. The PARENT agent never sees
    any of this back-and-forth -- only whatever this function returns.
    That's context isolation in one function.
    """
    print(f"    [subagent] researching: {topic!r}")

    fake_tools = [{
        "name": "lookup_fact",
        "description": "Look up one fact about a topic.",
        "input_schema": {
            "type": "object",
            "properties": {"topic": {"type": "string"}},
            "required": ["topic"],
        },
    }]

    def lookup_fact(topic):
        # Faked on purpose -- swap for a real search/DB call in production.
        facts = {
            "mars": "Mars has a day length of about 24 hours 37 minutes.",
            "moon": "The Moon is drifting away from Earth by ~3.8cm per year.",
        }
        return facts.get(topic.lower(), f"No fact found for {topic!r}.")

    sub_messages = [{"role": "user", "content": f"Find one interesting fact about {topic}."}]

    for _ in range(4):   # its own small safety ceiling, independent of the parent's
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=300,
            system="You are a research assistant. Use lookup_fact, then "
                   "report the fact in one short sentence.",
            tools=fake_tools,
            messages=sub_messages,
        )
        sub_messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            # This is the ONLY thing that crosses back to the parent.
            return "".join(b.text for b in response.content if b.type == "text")

        results = []
        for block in response.content:
            if block.type == "tool_use":
                output = lookup_fact(**block.input)
                print(f"    [subagent] lookup_fact({block.input}) -> {output}")
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": output,
                })
        sub_messages.append({"role": "user", "content": results})

    return "Subagent gave up."


# ---------------------------------------------------------------------------
# THE PARENT AGENT. From its point of view, "research_subagent" is just
# another tool in the tools list -- described the same way get_weather was
# in earlier scripts. It has NO idea the "tool" it's calling secretly runs
# an entire multi-turn conversation with its own model.
# ---------------------------------------------------------------------------
parent_tools = [
    {
        "name": "research_subagent",
        "description": "Delegate a research question to a specialist "
                        "researcher and get back a one-sentence summary.",
        "input_schema": {
            "type": "object",
            "properties": {"topic": {"type": "string"}},
            "required": ["topic"],
        },
    }
]

PARENT_TOOL_FUNCTIONS = {"research_subagent": research_subagent}


def run_parent_agent(user_message, max_iterations=6):
    messages = [{"role": "user", "content": user_message}]

    for iteration in range(1, max_iterations + 1):
        print(f"--- parent iteration {iteration} ---")
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=1024,
            system="You are a helpful assistant. Delegate research "
                   "questions to research_subagent instead of guessing.",
            tools=parent_tools,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")

        results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"  parent delegates to {block.name}({block.input})")
                func = PARENT_TOOL_FUNCTIONS[block.name]
                output = func(**block.input)      # <-- runs the WHOLE subagent
                print(f"  subagent returned: {output!r}")
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": output,
                })
        messages.append({"role": "user", "content": results})

    return "Parent gave up."


answer = run_parent_agent(
    "Tell me something interesting about Mars, and something about the Moon."
)

print()
print("=" * 60)
print("FINAL ANSWER (from the parent)")
print("=" * 60)
print(answer)

# ---------------------------------------------------------------------------
# THE KEY INSIGHT FOR THE EXAM:
#
# "Spawning a subagent" is not a special API feature. There is no
# spawn_subagent() call in the SDK. It's an architectural PATTERN: a tool
# whose implementation happens to be another full agentic loop. Anything
# that changes model, system prompt, or toolset -- and returns only a
# summary -- counts as a subagent, whether you call it that or not.
#
# Task decomposition is the DECISION that comes before this: looking at a
# big vague request ("write me a report on Mars and the Moon") and choosing
# to split it into smaller, independently-solvable pieces, each handed to
# its own subagent with a narrow job.
# ---------------------------------------------------------------------------
