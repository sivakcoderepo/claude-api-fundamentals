"""
31_prompt_caching.py -- Domain 5: pay full price once, pennies after.

Every call so far re-sent (and re-paid for) the full system prompt every
single time. Prompt caching lets the API reuse a previously-processed
prefix instead of reprocessing it -- a cache HIT costs 10% of base input
price; a cache WRITE costs 125% of base input price (5-minute TTL). Two
ways to turn it on: one field for "just cache the growing conversation
automatically," or explicit breakpoints for fine-grained control.

Run it:   python 31_prompt_caching.py
(Run it twice in a row within a few minutes to see the second run hit
the cache from the first.)
"""

import anthropic

client = anthropic.Anthropic()

# A system prompt long enough to clear the minimum cacheable length for
# Sonnet models (1,024 tokens) -- padded deliberately, since a short
# system prompt is silently NOT cached, no error, just no cache fields.
LONG_SYSTEM_PROMPT = (
    "You are a literary analysis assistant specializing in 19th-century "
    "British fiction. " * 60
)

# ---------------------------------------------------------------------------
# 1. AUTOMATIC CACHING -- one top-level cache_control field. The system
# finds the last cacheable block and caches everything up to it. Best for
# growing multi-turn conversations where you don't want to manage
# breakpoints yourself.
# ---------------------------------------------------------------------------
response1 = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=200,
    cache_control={"type": "ephemeral"},
    system=LONG_SYSTEM_PROMPT,
    messages=[{"role": "user", "content": "In one sentence, what era does your specialty cover?"}],
)
u1 = response1.usage
print("=== First call ===")
print(f"cache_creation_input_tokens: {u1.cache_creation_input_tokens}")
print(f"cache_read_input_tokens:     {u1.cache_read_input_tokens}")
print(f"input_tokens (uncached):     {u1.input_tokens}")

response2 = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=200,
    cache_control={"type": "ephemeral"},
    system=LONG_SYSTEM_PROMPT,
    messages=[{"role": "user", "content": "And in one sentence, what's your favorite technique to analyze?"}],
)
u2 = response2.usage
print()
print("=== Second call, same system prompt ===")
print(f"cache_creation_input_tokens: {u2.cache_creation_input_tokens}")
print(f"cache_read_input_tokens:     {u2.cache_read_input_tokens}  <-- should be > 0 now")
print(f"input_tokens (uncached):     {u2.input_tokens}")

# ---------------------------------------------------------------------------
# 2. EXPLICIT BREAKPOINTS -- cache_control on a SPECIFIC content block,
# for when different parts of your prompt change at different frequencies
# (tool definitions rarely change; today's context changes daily). The
# critical rule, worth memorizing verbatim: place the breakpoint on the
# LAST BLOCK THAT STAYS IDENTICAL across the requests you want to share a
# cache -- never on content that changes every call (like a timestamp).
# ---------------------------------------------------------------------------
response3 = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=200,
    system=[
        {
            "type": "text",
            "text": LONG_SYSTEM_PROMPT,
            "cache_control": {"type": "ephemeral"},  # <-- breakpoint on the STABLE part
        },
    ],
    messages=[{
        "role": "user",
        # this varies every call -- correctly NOT where the breakpoint is
        "content": "One more sentence: what's a good starting novel for a beginner?",
    }],
)
print()
print("=== Explicit breakpoint, system prompt only ===")
print(f"cache_read_input_tokens: {response3.usage.cache_read_input_tokens}")

# ---------------------------------------------------------------------------
# Facts worth having exact for the exam:
#
# 1. Cache lifetime is 5 minutes by DEFAULT, measured from the start of
#    the request that wrote or read it -- not from when its response
#    finished. A response that streams for 4 minutes leaves only ~1
#    minute before a follow-up must land to hit the cache. A 1-hour TTL
#    is available at 2x the write cost: {"type": "ephemeral", "ttl": "1h"}.
#
# 2. THE #1 MISTAKE (named explicitly in the docs): putting the breakpoint
#    on a block that changes every request (a timestamp, the incoming
#    user message). Cache WRITES happen only at the exact breakpoint --
#    the lookback that finds a prior write does NOT search for "content
#    that happens to be stable," it only finds entries a PRIOR request
#    already wrote at that same position. A moving breakpoint never
#    accumulates a match.
#
# 3. The lookback window is 20 blocks. If a growing conversation pushes
#    your single breakpoint more than 20 blocks past the last write, the
#    cache silently stops hitting -- add a second breakpoint closer to
#    that position so a write accumulates there too.
#
# 4. Minimum cacheable length varies by model: 1,024 tokens for Sonnet 5 /
#    Sonnet 4.6 / Sonnet 4.5, 512 for Opus 5. A prompt shorter than the
#    minimum is silently NOT cached -- no error, cache_creation and
#    cache_read both just read 0. Check the usage fields, don't assume.
#
# 5. Caching changes cost, never the model's actual output. What Claude
#    generates is byte-for-byte identical to an uncached call -- caching
#    is purely an infrastructure optimization, not a behavior change.
#
# 6. Up to 4 explicit breakpoints per request. Automatic caching uses one
#    of those 4 slots, so it composes with up to 3 more explicit ones.
# ---------------------------------------------------------------------------
