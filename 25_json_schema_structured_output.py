"""
25_json_schema_structured_output.py -- Domain 4: guaranteed-valid JSON.

Every earlier script that wanted JSON back had to ASK nicely and hope --
Claude usually complies, but "usually" means your code still needs
json.loads() wrapped in a try/except and a retry loop for the times it
doesn't. `output_config.format` removes the hoping: the API compiles your
JSON schema into a grammar that CONSTRAINS which tokens Claude can
generate, so the response is schema-valid by construction, not by
convention.

This is the modern replacement for the old trick of prefilling the
assistant turn with "{" to bias Claude toward JSON -- and prefilling the
final turn is no longer even accepted by current models (see script 27
and the README for why).

Run it:   python 25_json_schema_structured_output.py
"""

import json

import anthropic

client = anthropic.Anthropic()

email = (
    "Hi team, this is Jordan Lee (jordan.lee@example.com). We're evaluating "
    "vendors for our Q1 rollout and I'd like to see a demo of the "
    "Enterprise tier sometime next Thursday afternoon if possible."
)

schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "email": {"type": "string"},
        "plan_interest": {"type": "string"},
        "demo_requested": {"type": "boolean"},
    },
    "required": ["name", "email", "plan_interest", "demo_requested"],
    # required on every object when using structured outputs: without this,
    # the request still works, but Claude could add fields you never asked
    # for, since nothing constrains it to your exact property set
    "additionalProperties": False,
}

response = client.messages.create(
    model="claude-opus-5",
    max_tokens=500,
    messages=[{
        "role": "user",
        "content": f"Extract the key information from this email:\n\n{email}",
    }],
    output_config={"format": {"type": "json_schema", "schema": schema}},
)

raw = next(b.text for b in response.content if b.type == "text")
print("Raw text block:", raw)

# ---------------------------------------------------------------------------
# THE GUARANTEE: this json.loads() call cannot fail on malformed syntax,
# and the result cannot be missing a required field or have the wrong
# type for one -- both are enforced by the grammar during generation, not
# checked afterward.
# ---------------------------------------------------------------------------
parsed = json.loads(raw)
print()
print("Parsed:", parsed)
assert isinstance(parsed["demo_requested"], bool)
assert set(parsed.keys()) == {"name", "email", "plan_interest", "demo_requested"}
print("Schema conformance verified -- no retry loop needed.")

# ---------------------------------------------------------------------------
# Six things worth knowing precisely for the exam:
#
# 1. Two DIFFERENT features share this doc page, and they solve different
#    problems: output_config.format ("JSON outputs") controls WHAT CLAUDE
#    SAYS -- its final text response. strict: true on a tool ("strict tool
#    use," script 18) controls HOW CLAUDE CALLS YOUR FUNCTIONS -- tool
#    input, not response text. You can use both in the SAME request when
#    an agentic workflow needs guaranteed-valid tool calls AND a
#    guaranteed-valid structured final answer.
#
# 2. SDK shortcut: client.messages.parse() takes a Pydantic model directly
#    (output_format=YourModel) and returns response.parsed_output already
#    validated -- no manual json.loads() or schema dict needed. Same
#    underlying mechanism, less boilerplate.
#
# 3. Property ORDER in the output follows your schema order, with one
#    twist: required properties are emitted first, then optional ones --
#    regardless of where you wrote them in the schema. If field order
#    matters to you, mark everything required.
#
# 4. Two failure modes still exist despite the "guarantee": a safety
#    refusal (stop_reason == "refusal") can produce non-schema text
#    because the refusal message overrides the grammar, and hitting
#    max_tokens (stop_reason == "max_tokens") can cut the JSON off mid-
#    object. Always check stop_reason before trusting the parse.
#
# 5. First use of a new schema pays a one-time grammar-compilation latency
#    cost; the compiled grammar is then cached for 24 hours. Changing the
#    schema (or the tool set, if combined with tools) invalidates that
#    cache -- and also invalidates prompt caching for the thread.
#
# 6. Incompatible with message prefilling and with citations on the same
#    request (citations need to interleave citation blocks with text,
#    which conflicts with a strict grammar) -- attempting either returns
#    a 400 error.
# ---------------------------------------------------------------------------
