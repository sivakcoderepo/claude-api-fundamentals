"""
22_clear_direct_role_prompting.py -- Domain 4: the two cheapest levers.

Before XML tags, examples, or JSON schemas, prompt engineering starts with
two things that cost nothing to try: being specific instead of vague, and
giving Claude a role in `system`. Same underlying model, same question,
different framing -- watch the output quality gap.

The docs' own test for "clear enough": show your prompt to a colleague
with minimal context on the task and ask them to follow it. If they'd be
confused, Claude will be too.

Run it:   python 22_clear_direct_role_prompting.py
"""

import anthropic

client = anthropic.Anthropic()

question = "Review this function for issues:\n\ndef div(a, b):\n    return a / b"

# ---------------------------------------------------------------------------
# 1. VAGUE -- no format, no criteria, no role. Claude has to guess what
#    "review" means to you: style? correctness? both? how long a reply?
# ---------------------------------------------------------------------------
vague = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=400,
    messages=[{"role": "user", "content": question}],
)
print("=== VAGUE ===")
print(vague.content[0].text)
print()

# ---------------------------------------------------------------------------
# 2. CLEAR + ROLE -- system= sets a role (focuses tone and what "counts"
#    as relevant), and the user turn spells out exactly what a good answer
#    looks like: which category of bug, what format, how long.
# ---------------------------------------------------------------------------
clear = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=400,
    system=(
        "You are a senior Python code reviewer. You focus exclusively on "
        "correctness bugs -- not style, not naming, not formatting."
    ),
    messages=[{
        "role": "user",
        "content": (
            "Review this function for correctness bugs only. For each bug "
            "found, give: (1) the input that triggers it, (2) the "
            "exception or wrong result it produces, (3) a one-line fix. "
            "If there are no correctness bugs, say so in one sentence.\n\n"
            "def div(a, b):\n    return a / b"
        ),
    }],
)
print("=== CLEAR + ROLE ===")
print(clear.content[0].text)

# ---------------------------------------------------------------------------
# What changed between the two calls, and why it matters for the exam:
#
# 1. `system` is not "extra context" -- it's the cheapest, most durable way
#    to shape tone and scope across an entire conversation. One sentence
#    ("You are a senior Python code reviewer... correctness bugs only")
#    did more to narrow the answer than paragraphs of user-turn instruction
#    would have.
#
# 2. Specificity beats politeness. "Review this function" is a request
#    Claude has to interpret. "For each bug: input, exception, one-line
#    fix" is a request Claude can execute against directly -- there's
#    nothing left to guess.
#
# 3. If you want "above and beyond" behavior (extra edge cases considered,
#    unusually thorough output), the docs are explicit: ask for it. Claude
#    will not infer "go above and beyond" from a vague prompt on its own --
#    current models follow instructions closely rather than reading between
#    the lines, so an unstated expectation usually just goes unmet.
#
# 4. Adding a REASON strengthens an instruction beyond just stating it. e.g.
#    "...focus on correctness bugs only, because style feedback here goes
#    through a separate linter step" gives Claude a goal it can generalize
#    from, not just a rule to pattern-match against.
# ---------------------------------------------------------------------------
