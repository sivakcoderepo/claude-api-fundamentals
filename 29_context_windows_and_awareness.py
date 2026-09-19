"""
29_context_windows_and_awareness.py -- Domain 5: what actually fills the
window, and how Claude tracks it.

The "context window" isn't just your messages -- it's the system prompt,
every message (including tool results, images, documents), your tool
definitions, AND everything Claude generates (including thinking), all
added together. This script makes that concrete by reading the `usage`
field, then shows the newest wrinkle: current Sonnet models can see their
own remaining budget mid-conversation, without you doing anything.

Run it:   python 29_context_windows_and_awareness.py
"""

import anthropic

client = anthropic.Anthropic()

# ---------------------------------------------------------------------------
# 1. EVERYTHING COUNTS -- read usage after a normal call and see the
# breakdown. Note there's no separate "system prompt tokens" field; it's
# folded into input_tokens along with everything else in the request.
# ---------------------------------------------------------------------------
response = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=300,
    system="You are a concise technical writer.",
    messages=[{"role": "user", "content": "Explain what a context window is in two sentences."}],
)
print("input_tokens:", response.usage.input_tokens)
print("output_tokens:", response.usage.output_tokens)
print("(system prompt + messages + tool defs all folded into input_tokens)")
print()

# ---------------------------------------------------------------------------
# 2. CONTEXT AWARENESS -- Claude Sonnet 5 (among others) tracks its OWN
# remaining budget. You never send this yourself; the API injects it into
# the system prompt automatically:
#
#     <budget:token_budget>200000</budget:token_budget>
#
# and after every tool call, an update:
#
#     <system_warning>Token usage: 35000/200000; 165000 remaining</system_warning>
#
# There's nothing to call to demonstrate this directly -- it's invisible
# machinery -- but you can observe its EFFECT: ask Claude directly about
# its remaining budget in a long-ish conversation and it can answer
# sensibly, because it's not guessing.
# ---------------------------------------------------------------------------
awareness_check = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=200,
    messages=[{
        "role": "user",
        "content": "Roughly how much of your context window have we used so far in this conversation?",
    }],
)
print("Claude's self-report:", awareness_check.content[0].text)
print()

# ---------------------------------------------------------------------------
# 3. OVERFLOW BEHAVIOR -- what happens when a response would exceed the
# window. On Claude 4.5+ models, if input + max_tokens exceeds the context
# window, the API doesn't reject the request up front -- it accepts it,
# and if generation actually hits the wall, stop_reason becomes
# "model_context_window_exceeded" instead of erroring. This requires the
# beta namespace on some models; Sonnet 5 supports it without a beta
# header.
# ---------------------------------------------------------------------------
big_response = client.beta.messages.create(
    model="claude-sonnet-5",
    max_tokens=20000,
    messages=[{"role": "user", "content": "Write as long and detailed an essay as you can about the history of computing."}],
)
print("stop_reason:", big_response.stop_reason)
if big_response.stop_reason == "model_context_window_exceeded":
    print("Hit the context window limit before max_tokens -- response is still valid, just capped by window size rather than your max_tokens setting.")
elif big_response.stop_reason == "max_tokens":
    print("Hit max_tokens first -- context window had more room to spare.")
else:
    print("Finished naturally within both limits.")

# ---------------------------------------------------------------------------
# Facts worth having exact for the exam:
#
# 1. Context window sizes: Claude Sonnet 5, Sonnet 4.6, and every current
#    Opus model default to a 1M-token window (no beta header needed,
#    billed at standard pricing). Claude Sonnet 4.5 and Haiku 4.5 stay at
#    200k. A single 1M-window request can generate up to 128k output
#    tokens and include up to 600 images/PDF pages (100 on 200k models).
#
# 2. If the INPUT ALONE exceeds the window, you get a 400
#    invalid_request_error ("prompt is too long") -- always, on every
#    model. model_context_window_exceeded is specifically for the case
#    where input fits but input + max_tokens might not, and generation
#    actually runs into the ceiling.
#
# 3. Prompt caching doesn't shrink the window. Cached tokens still occupy
#    context space -- caching changes what you're BILLED for those
#    tokens, not whether they count toward the limit. cache_read and
#    cache_creation tokens both count toward the window alongside
#    input_tokens.
#
# 4. Context awareness is automatic and model-specific: Sonnet 5, Sonnet
#    4.6, Sonnet 4.5, and Haiku 4.5 get the injected budget tags. Opus
#    4.7+ models, Fable 5, and Mythos 5 do NOT -- on those, use the
#    (beta) task budgets feature instead if you need an explicit ceiling
#    Claude can reason about.
#
# 5. "Context rot" is the exam's name for the core reason any of this
#    matters: more tokens in context isn't free -- accuracy and recall
#    measurably degrade as token count grows, so curating what's in
#    context matters as much as how much room is technically available.
# ---------------------------------------------------------------------------
