"""
27_chain_of_thought_scratchpad.py -- Domain 4: reasoning out loud, two ways.

"Chain of thought" (CoT) means getting Claude to reason step by step
before answering, instead of jumping straight to a final answer -- this
reliably improves accuracy on math, logic, and multistep problems.

There are two ways to get it on current models:

1. ADAPTIVE THINKING (the modern default) -- Claude decides on its own
   when and how much to think, using a real `thinking` content block
   that's separate from its final answer. On Claude Sonnet 5 and Claude
   Opus 5, this is ON BY DEFAULT even if you never touch the `thinking`
   parameter.

2. MANUAL <thinking>/<answer> TAGS -- a fallback for when thinking is off,
   or for older/simpler models. You just ask for it in the prompt and
   parse the tags yourself.

Run it:   python 27_chain_of_thought_scratchpad.py
"""

import re

import anthropic

client = anthropic.Anthropic()

problem = (
    "A store had 340 units of a product. They sold 15% of stock on Monday, "
    "then received a restock of 60 units, then sold 25% of the NEW total "
    "on Tuesday. How many units are left?"
)

# ---------------------------------------------------------------------------
# 1. ADAPTIVE THINKING -- default on Sonnet 5 / Opus 5, nothing to
# configure. The response can contain a "thinking" block ahead of the
# "text" block; loop over content and separate them.
# ---------------------------------------------------------------------------
response = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=1500,
    messages=[{"role": "user", "content": problem}],
)

print("=== ADAPTIVE THINKING (default) ===")
for block in response.content:
    if block.type == "thinking":
        print("[thinking block, first 300 chars]:")
        print(block.thinking[:300], "...")
    elif block.type == "text":
        print("[final answer]:", block.text)
print()

# ---------------------------------------------------------------------------
# 2. CONTROLLING THINKING DEPTH -- `effort` (in output_config) is the
# modern lever, replacing the old manual `budget_tokens` token cap. Higher
# effort -> more thinking -> generally better answers on hard problems,
# at the cost of latency and tokens.
# ---------------------------------------------------------------------------
low_effort = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=1500,
    thinking={"type": "adaptive"},
    output_config={"effort": "low"},
    messages=[{"role": "user", "content": problem}],
)
thinking_len = sum(
    len(b.thinking) for b in low_effort.content if b.type == "thinking"
)
print(f"=== effort='low' -- thinking block length: {thinking_len} chars ===")
print()

# ---------------------------------------------------------------------------
# 3. MANUAL CoT WITH TAGS -- the fallback pattern for when thinking is off,
# or when you specifically want the reasoning steps forced into a
# structure you parse yourself. Not the default choice on current models,
# but worth knowing cold for the exam.
# ---------------------------------------------------------------------------
manual_cot = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=1500,
    # `thinking` deliberately left unset -- most of the time you'd layer
    # tags ON TOP of adaptive thinking rather than instead of it; shown
    # here as its own call, isolated, for clarity.
    messages=[{
        "role": "user",
        "content": (
            f"{problem}\n\n"
            "Work through this step by step inside <thinking> tags, then "
            "give ONLY the final number inside <answer> tags."
        ),
    }],
)
full_text = "".join(b.text for b in manual_cot.content if b.type == "text")
match = re.search(r"<answer>(.*?)</answer>", full_text, re.DOTALL)
print("=== MANUAL <thinking>/<answer> TAGS ===")
print("Parsed final answer:", match.group(1).strip() if match else "(not found)")

# ---------------------------------------------------------------------------
# Facts worth having exact for the exam:
#
# 1. On Claude Opus 5 and Claude Sonnet 5, thinking is ON BY DEFAULT when
#    you omit the `thinking` parameter entirely -- unlike Opus 4.6/4.7 and
#    Sonnet 4.6, where thinking defaults OFF unless you request it. Don't
#    assume "no thinking param = no thinking" on current models.
#
# 2. `effort` replaced manual `budget_tokens` extended thinking as the
#    control knob. On Claude 4.7 and later models, PASSING budget_tokens
#    RETURNS A 400 ERROR -- it's not just discouraged, it's rejected. If
#    you see budget_tokens in a tutorial, it's targeting an older model.
#
# 3. Multishot examples work WITH thinking: put <thinking> tags inside
#    your few-shot examples (script 23) to demonstrate the reasoning
#    STYLE you want, and Claude generalizes that pattern into its own
#    thinking blocks.
#
# 4. "Ask Claude to self-check" (append "verify your answer against
#    [criteria] before finishing") reliably catches errors in math and
#    coding -- with one exception: Claude Opus 5 already verifies its own
#    work by default, so bolting this instruction on top there just adds
#    tokens and latency without improving accuracy.
#
# 5. Grammar-constrained structured output (script 25) and thinking
#    compose cleanly: the schema grammar applies only to Claude's final
#    response, not to thinking blocks or tool calls, so Claude can reason
#    freely and still land on a schema-valid final answer.
# ---------------------------------------------------------------------------
