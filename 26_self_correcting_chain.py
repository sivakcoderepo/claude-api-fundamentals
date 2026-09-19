"""
26_self_correcting_chain.py -- Domain 4: draft, review, refine as three
separate calls.

Claude's latest models handle most multistep reasoning internally via
adaptive thinking (script 27) or native subagent orchestration -- you
don't need to hand-roll a loop for everything anymore. But explicit prompt
CHAINING still earns its keep in one specific case: when you need to
INSPECT an intermediate output, log it, or branch on it, before the next
step runs. That's exactly what a review/refine pipeline needs -- you want
the critique on record, not buried inside one model's internal reasoning.

The pattern: generate a draft -> have Claude review the draft against
explicit criteria -> have Claude refine the draft using that review. Three
API calls, three artifacts you can inspect, log, or gate a human
approval on.

Run it:   python 26_self_correcting_chain.py
"""

import json

import anthropic

client = anthropic.Anthropic()

source_text = (
    "Reached out to Marcus @ Fintech Solutions on the 14th, he said budget "
    "was approved for Q2 and they're looking at ~200 seats. Follow up "
    "needed on procurement contact -- he mentioned someone named Dana but "
    "wasn't sure of the last name or department."
)

extraction_schema = {
    "type": "object",
    "properties": {
        "contact_name": {"type": "string"},
        "company": {"type": "string"},
        "seat_count": {"type": "integer"},
        "budget_status": {"type": "string"},
        "open_questions": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "contact_name", "company", "seat_count", "budget_status", "open_questions"
    ],
    "additionalProperties": False,
}


def extract(text, extra_instruction=""):
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": f"Extract deal information from this note.\n{extra_instruction}\n\nNote: {text}",
        }],
        output_config={"format": {"type": "json_schema", "schema": extraction_schema}},
    )
    return json.loads(next(b.text for b in response.content if b.type == "text"))


# ---------------------------------------------------------------------------
# STEP 1: draft. A plain extraction, no review yet.
# ---------------------------------------------------------------------------
draft = extract(source_text)
print("=== DRAFT ===")
print(json.dumps(draft, indent=2))

# ---------------------------------------------------------------------------
# STEP 2: review. A SEPARATE call, told nothing about how the draft was
# produced -- only shown the source and the draft, and asked to critique
# against explicit criteria. This is the "self-correction" chaining
# pattern named in the docs: generate -> review against criteria -> refine.
# ---------------------------------------------------------------------------
review_response = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=400,
    messages=[{
        "role": "user",
        "content": (
            "You are reviewing an extraction for completeness and honesty "
            "about uncertainty. Source note:\n"
            f"{source_text}\n\n"
            "Extracted JSON:\n"
            f"{json.dumps(draft)}\n\n"
            "Criteria: (1) does seat_count reflect that the note says "
            "'~200' is approximate, not exact? (2) is 'Dana' captured as "
            "an open question given the last name and department are "
            "unknown? (3) any field that guesses information not actually "
            "in the note? List specific problems, or say 'no issues' if "
            "none."
        ),
    }],
)
critique = review_response.content[0].text
print()
print("=== REVIEW ===")
print(critique)

# ---------------------------------------------------------------------------
# STEP 3: refine. A THIRD call, given the original note, the draft, AND
# the critique, asked to produce a corrected extraction -- still through
# the same schema, so the output stays guaranteed-valid JSON.
# ---------------------------------------------------------------------------
refined = extract(
    source_text,
    extra_instruction=(
        f"A reviewer found these issues with a previous attempt -- correct "
        f"for them: {critique}"
    ),
)
print()
print("=== REFINED ===")
print(json.dumps(refined, indent=2))

# ---------------------------------------------------------------------------
# Why three calls instead of one better-prompted call:
#
# 1. Inspectability. If this were a single call with an internal
#    "think it through carefully" instruction, you'd never see the
#    critique that caught the "~200 is approximate" issue. Here it's a
#    logged artifact -- useful for debugging, auditing, or building a
#    dataset of what kinds of mistakes recur.
#
# 2. Branch points. Between steps 2 and 3, you could add: if critique
#    contains no issues, skip refinement entirely and save a call. Or:
#    if critique flags a specific field, route to a specialized
#    re-extraction prompt just for that field. A single call gives you no
#    such hook.
#
# 3. This is "self-correcting extraction" and a two-pass review
#    architecture in miniature -- the same shape scales to N reviewer
#    passes, or to running the SAME extraction multiple times with
#    different phrasing and reconciling disagreements (multi-instance
#    review), when a single pass isn't reliable enough for the stakes
#    involved.
#
# 4. Chaining costs latency and tokens -- three round trips instead of
#    one. Reach for it when you need the inspection point, not by default
#    for every task; for most multistep reasoning, letting Claude think
#    it through in one call (script 27) is faster and often just as good.
# ---------------------------------------------------------------------------
