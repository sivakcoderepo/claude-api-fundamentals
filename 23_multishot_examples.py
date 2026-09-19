"""
23_multishot_examples.py -- Domain 4: examples beat descriptions.

You can *describe* a format in prose, or you can *show* Claude a few
examples of it. Examples win, especially for output format, tone, and
consistency across many calls -- the docs call this few-shot / multishot
prompting. Zero-shot below drifts in format call to call; three-shot
below doesn't.

Run it:   python 23_multishot_examples.py
"""

import anthropic

client = anthropic.Anthropic()

feedback_items = [
    "The app crashes every time I try to export a PDF on my iPad.",
    "Love the new dark mode! Wish the accent color was configurable too.",
    "Been waiting 3 weeks for a refund on order #48213, nobody responds.",
]

# ---------------------------------------------------------------------------
# ZERO-SHOT -- described in prose only. Run it on all three, and you'll
# typically see the format wobble: sometimes a sentence, sometimes a list,
# sometimes it adds fields you didn't ask for.
# ---------------------------------------------------------------------------
print("=== ZERO-SHOT (described, not shown) ===")
for item in feedback_items:
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=150,
        messages=[{
            "role": "user",
            "content": (
                f"Classify this customer feedback by category (bug, "
                f"feature_request, or complaint) and urgency (low, medium, "
                f"high). Feedback: \"{item}\""
            ),
        }],
    )
    print(response.content[0].text)
    print("---")

# ---------------------------------------------------------------------------
# FEW-SHOT -- three worked examples, wrapped in <example> tags so Claude
# can tell them apart from instructions. Notice the examples are DIVERSE
# (one of each category, one of each urgency level) so Claude generalizes
# the pattern instead of copying incidental details.
# ---------------------------------------------------------------------------
FEWSHOT_PROMPT = """Classify customer feedback by category and urgency.
Respond with exactly two lines in this format:
category: <bug|feature_request|complaint>
urgency: <low|medium|high>

Here are examples of the expected input/output pattern:

<examples>
<example>
Feedback: "Search results are wrong when I filter by date range."
category: bug
urgency: high
</example>
<example>
Feedback: "Would be nice to have keyboard shortcuts for common actions."
category: feature_request
urgency: low
</example>
<example>
Feedback: "I was charged twice for my subscription this month."
category: complaint
urgency: high
</example>
</examples>

Now classify this feedback:
Feedback: "{item}\""""

print()
print("=== FEW-SHOT (three worked examples) ===")
for item in feedback_items:
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=50,
        messages=[{"role": "user", "content": FEWSHOT_PROMPT.format(item=item)}],
    )
    print(response.content[0].text)
    print("---")

# ---------------------------------------------------------------------------
# What to notice, and what the exam wants you to know by name:
#
# 1. This pattern is "few-shot" or "multishot" prompting -- the number of
#    examples ("shots") you provide before the real input. 0 examples =
#    zero-shot. The docs recommend 3-5 examples for best results.
#
# 2. <example> / <examples> tags aren't decorative. They're the boundary
#    Claude uses to tell "here's a worked sample" apart from "here's an
#    instruction to follow" -- the same XML-structuring idea covered in
#    script 24, applied specifically to examples.
#
# 3. Examples must be RELEVANT (mirror your real use case) and DIVERSE
#    (cover different categories/edge cases). Three examples that are all
#    "bug, high urgency" would teach Claude the wrong lesson -- it might
#    start defaulting every input to that pattern.
#
# 4. You can even ask Claude to critique your own example set: "Are these
#    examples diverse enough? What edge case am I missing?" -- treating
#    example curation itself as a task Claude can help with.
# ---------------------------------------------------------------------------
