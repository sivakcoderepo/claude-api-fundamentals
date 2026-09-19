"""
35_refusals_and_fallback.py -- Domain 5: a decline is a 200, not a
retry-with-backoff.

Claude Fable 5 and Claude Opus 5 run safety classifiers that can decline
a request. Critically, a refusal is NOT an exception -- it's a normal
HTTP 200 response with stop_reason == "refusal". Code that only has a
try/except around API calls will walk right past a refusal thinking it
got a real answer, unless it explicitly checks stop_reason. This script
shows the detection, then the modern fix: server-side fallback, which
retries the SAME request on another model inside a single API call.

This script deliberately sends an ordinary, benign question -- it is not
trying to trigger a refusal. The point is that the handling code below is
CORRECT regardless of which branch fires; you should never need to know
in advance whether a given request will be declined.

Run it:   python 35_refusals_and_fallback.py
"""

import anthropic

client = anthropic.Anthropic()

# ---------------------------------------------------------------------------
# 1. SERVER-SIDE FALLBACK -- fallbacks="default" tells the API: if this
# model declines, automatically retry on whatever model Anthropic
# recommends for that refusal category, and give me back ONE response
# either way. Requires the beta header and client.beta.messages.
# ---------------------------------------------------------------------------
response = client.beta.messages.create(
    model="claude-fable-5",
    max_tokens=500,
    messages=[{"role": "user", "content": "What's a good approach to rate-limiting a public API?"}],
    fallbacks="default",
    betas=["server-side-fallback-2026-07-01"],
)

print("stop_reason:", response.stop_reason)
print("model that actually answered:", response.model)

# ---------------------------------------------------------------------------
# 2. DETECTING WHETHER A FALLBACK RAN -- check usage.iterations for a
# "fallback_message" entry. A "message" entry alone means the requested
# model answered directly; a fallback_message entry means SOME model in
# the chain declined and another one served the response instead.
# ---------------------------------------------------------------------------
fallback_ran = any(
    getattr(it, "type", None) == "fallback_message"
    for it in (response.usage.iterations or [])
)
print("fallback ran:", fallback_ran)

if response.stop_reason == "refusal":
    # Every model in the chain declined -- stop_details tells you why the
    # LAST one did. category and explanation can both be None even here;
    # that's a valid, permanent value, not a bug.
    print("declined -- category:", response.stop_details.category)
    print("explanation:", response.stop_details.explanation)
else:
    text = next(b.text for b in response.content if b.type == "text")
    print("answer:", text[:200])

# ---------------------------------------------------------------------------
# 3. CONTINUING THE CONVERSATION after a fallback -- append response.content
# back exactly as received. The `fallback` content block that marks the
# handoff point must stay in place; the API uses its position to validate
# any thinking blocks around it.
# ---------------------------------------------------------------------------
messages = [
    {"role": "user", "content": "What's a good approach to rate-limiting a public API?"},
    {"role": "assistant", "content": response.content},
]
print()
print(f"Conversation ready to continue -- {len(messages)} messages, "
      f"fallback block (if any) preserved automatically.")

# ---------------------------------------------------------------------------
# Facts worth having exact for the exam:
#
# 1. Refusal billing: a refusal BEFORE any output costs you nothing --
#    content is empty, usage shows token counts but they aren't charged.
#    A refusal MID-STREAM does bill the input tokens and whatever output
#    had already streamed. Either way it still counts against your rate
#    limit.
#
# 2. Only a SAFETY DECLINE triggers fallback -- a rate limit, overload, or
#    server error on the primary model is returned to you as a normal
#    error/exception, untouched by the fallbacks parameter.
#
# 3. Three ways to get a retry, matched to your situation: server-side
#    fallback (fallbacks="default" or an explicit list of up to 3 models,
#    Claude API only, one round trip); the SDK's built-in refusal-fallback
#    middleware (any platform, configured once on the client, handles
#    streaming too); or a fully manual retry using the fallback-credit
#    header if you're on raw HTTP. Never run both server-side fallback AND
#    the middleware on the same request.
#
# 4. Five named refusal categories: "cyber", "bio", "frontier_llm",
#    "reasoning_extraction" (asking Claude to expose its internal
#    reasoning as text -- use adaptive thinking instead), and
#    "general_harms". The docs are explicit that BENIGN work can still
#    trip several of these (legitimate security research, life sciences
#    work) -- a refusal is not proof the request was actually harmful.
#
# 5. Named pitfall from the docs, worth remembering verbatim: retrying a
#    refused request on the SAME model usually just earns another
#    refusal. Fallback only works if it targets a DIFFERENT model.
#
# 6. Batches don't get server-side fallback (a batch item using
#    `fallbacks` errors out per-item), and a refused batch item mints no
#    fallback credit -- retry refused batch items by resubmitting them
#    directly on a fallback model.
# ---------------------------------------------------------------------------
