"""
20_task_decomposition.py -- Domain 1: making the planning step EXPLICIT.

Back in 12_subagent_spawn.py, Claude split "Mars and the Moon" into two
separate research_subagent calls -- but that split just emerged naturally
from Claude reading the question. Nobody FORCED a planning step, and
nobody could see the plan before execution started.

This script does that on purpose, in two clearly separate phases:

  PHASE 1 -- PLAN:    Force Claude to call a `create_plan` tool BEFORE
                       anything else runs, using tool_choice. Its output
                       is a structured, inspectable list of subtasks.
  PHASE 2 -- EXECUTE:  Loop over that plan yourself and dispatch each
                       subtask.

Why bother separating them? Because you can now LOG the plan, show it to
a user for approval, reject a bad plan before spending a single dollar on
execution, or hand different subtasks to different specialist subagents --
none of which is possible if planning and doing are tangled into one
implicit decision inside a single tool call.

Run it:   python 20_task_decomposition.py
"""

import json

import anthropic

client = anthropic.Anthropic()

REQUEST = (
    "Write a short briefing comparing the weather-related risks of "
    "living in Phoenix, Arizona versus Miami, Florida."
)

# ---------------------------------------------------------------------------
# PHASE 1: PLAN
#
# create_plan isn't a "real" tool that does anything -- it's a structured
# output channel. Its only job is to force Claude to hand back a plan
# shaped exactly the way you specify, instead of free-form prose.
# ---------------------------------------------------------------------------
planning_tools = [
    {
        "name": "create_plan",
        "description": (
            "Break the user's request into a numbered list of independent "
            "subtasks that, together, fully answer it. Each subtask should "
            "be small enough for one specialist to research on its own."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "subtasks": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "integer"},
                            "description": {"type": "string"},
                        },
                        "required": ["id", "description"],
                    },
                }
            },
            "required": ["subtasks"],
        },
    }
]

plan_response = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=1024,
    tools=planning_tools,
    # FORCE this specific tool -- skip tool_choice="auto" entirely. We are
    # not asking Claude whether to plan; planning is mandatory, always the
    # first step, by construction.
    tool_choice={"type": "tool", "name": "create_plan"},
    messages=[{"role": "user", "content": REQUEST}],
)

plan_block = next(b for b in plan_response.content if b.type == "tool_use")
subtasks = plan_block.input["subtasks"]

print("=" * 60)
print("PHASE 1: THE PLAN (inspectable before any work happens)")
print("=" * 60)
for task in subtasks:
    print(f"  [{task['id']}] {task['description']}")
print()

# ---------------------------------------------------------------------------
# A real checkpoint: this is exactly where you'd add human approval, a
# budget check, or reject a plan that looks wrong -- BEFORE spending any
# tokens on execution. None of that is possible once planning and doing
# are fused into one step.
# ---------------------------------------------------------------------------
if len(subtasks) > 5:
    print("Plan has too many subtasks -- rejecting before execution.")
    raise SystemExit(1)


# ---------------------------------------------------------------------------
# PHASE 2: EXECUTE
#
# A small subagent (same shape as 12_subagent_spawn.py's research_subagent)
# that researches exactly ONE subtask description and returns a short
# summary. Deliberately simple -- the point of this script is the planning
# structure above it, not a fancy subagent.
# ---------------------------------------------------------------------------
def research_subagent(subtask_description):
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=300,
        system="Answer in 2-3 sentences, focused only on this specific subtask.",
        messages=[{"role": "user", "content": subtask_description}],
    )
    return "".join(b.text for b in response.content if b.type == "text")


print("=" * 60)
print("PHASE 2: EXECUTING THE PLAN")
print("=" * 60)
results = []
for task in subtasks:
    print(f"  Researching [{task['id']}]: {task['description']}")
    summary = research_subagent(task["description"])
    results.append(summary)
    print(f"    -> {summary}\n")

# ---------------------------------------------------------------------------
# Optionally, a final synthesis pass -- combine the independently-researched
# pieces into one coherent answer. This is the same "consolidate at the
# end" pattern real report-writing agents use.
# ---------------------------------------------------------------------------
combined = "\n\n".join(f"{t['description']}: {r}" for t, r in zip(subtasks, results))
synthesis = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=500,
    messages=[{
        "role": "user",
        "content": f"Combine these research notes into a short, coherent "
                   f"briefing answering: {REQUEST}\n\nNotes:\n{combined}",
    }],
)

print("=" * 60)
print("FINAL SYNTHESIZED ANSWER")
print("=" * 60)
print("".join(b.text for b in synthesis.content if b.type == "text"))

# ---------------------------------------------------------------------------
# Compare this file to script 12. There, "how to split the work" was a
# decision Claude made implicitly, once, buried inside normal tool-calling.
# Here, it's a separate, forced, INSPECTABLE artifact -- a plain Python
# list of dicts you can log, edit, reject, or show to a human -- before a
# single subagent runs. That distinction (implicit vs. explicit
# decomposition) is exactly what "task decomposition" names as its own
# exam topic, separate from "subagent spawning" itself.
# ---------------------------------------------------------------------------
