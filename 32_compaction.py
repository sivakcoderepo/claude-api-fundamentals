"""
32_compaction.py -- Domain 5: the conversation outlives its own history.

Long-running conversations eventually hit the context window ceiling.
Server-side compaction is Anthropic's recommended fix: when input tokens
cross a threshold you set, the API automatically summarizes everything
before that point INSIDE the response, hands you back a "compaction"
block, and every request after that continues from the summary instead
of the full transcript -- no client-side summarization code required.

This is a BETA feature: it needs the compact-2026-01-12 beta header and
lives under client.beta.messages, not client.messages.

Run it:   python 32_compaction.py
(The 50,000-token minimum trigger means a short demo conversation like
this one won't actually FIRE compaction -- the point of this script is
the plumbing: how to wire it up and how to detect + handle a compaction
block correctly when a real long-running conversation does trigger one.)
"""

import anthropic

client = anthropic.Anthropic()

messages = []


def chat(user_message):
    messages.append({"role": "user", "content": user_message})
    response = client.beta.messages.create(
        betas=["compact-2026-01-12"],
        model="claude-opus-5",
        max_tokens=1024,
        messages=messages,
        context_management={
            "edits": [
                {
                    "type": "compact_20260112",
                    # 50,000 is the enforced MINIMUM for the trigger value --
                    # real long-running agents typically set this much higher
                    # (100k-150k) so compaction fires rarely, not every turn.
                    "trigger": {"type": "input_tokens", "value": 50_000},
                    # Without this, the model occasionally calls a tool
                    # mid-summarization instead of writing a summary --
                    # only matters if this request also defines tools.
                    "instructions": (
                        "Summarize the transcript inside <summary></summary> "
                        "tags. Include what's needed to continue the task in "
                        "a future context window. Do not call any tools while "
                        "writing this summary; respond with text only."
                    ),
                }
            ]
        },
    )
    # Compaction blocks (if any) are automatically included when you
    # append the full response -- this is the ONE line that makes the
    # whole mechanism work correctly across turns.
    messages.append({"role": "assistant", "content": response.content})

    # Detect whether THIS turn triggered a compaction, for your own logging
    for block in response.content:
        if block.type == "compaction":
            print(f"[compaction fired -- summary is {len(block.content)} chars]")

    return next(b.text for b in response.content if b.type == "text")


print(chat("Help me plan a 3-day trip to Kyoto."))
print()
print(chat("Now add a half-day trip to Nara for the deer park."))
print()
print(chat("Roughly how many tokens has this conversation used so far?"))

# ---------------------------------------------------------------------------
# What a compaction actually looks like when it DOES fire, from the docs:
#
#   {
#     "content": [
#       {"type": "compaction", "content": "Summary of the conversation: ..."},
#       {"type": "text", "text": "Based on our conversation so far..."}
#     ]
#   }
#
# On the NEXT request, everything before that compaction block is
# automatically ignored by the API -- you can leave your full local
# messages list intact and let the server handle dropping the old
# content, or manually trim it yourself. Either works.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Facts worth having exact for the exam:
#
# 1. This requires the compact-2026-01-12 beta AND client.beta.messages --
#    calling client.messages.create with context_management set is a
#    silent no-op / error, not a graceful fallback.
#
# 2. Summarization uses the SAME model as your request -- there's no
#    option to route summarization to a cheaper model. Compaction itself
#    also costs an extra sampling step, which shows up in
#    usage.iterations (a "compaction" entry plus a "message" entry) and
#    counts toward both billing and rate limits.
#
# 3. pause_after_compaction (not used above) lets you intercept the
#    summary before the API continues -- useful for injecting "keep these
#    3 messages verbatim, don't summarize them" logic. Without it,
#    compaction and continuation happen in one response.
#
# 4. Compaction composes with prompt caching (script 31): add a
#    cache_control breakpoint at the END of your system prompt so the
#    system prompt cache survives a compaction event untouched, and only
#    the new summary needs a fresh cache write.
#
# 5. Known failure mode: when tools are defined, the model can call a
#    tool DURING the internal summarization step instead of producing a
#    summary -- you'll see a compaction block with content: null. The
#    `instructions` override above (explicitly forbidding tool calls
#    during the summary) is the documented fix.
#
# 6. Good fit: long agentic tasks, research that accumulates lots of
#    information, multistep work with measurable progress. Poor fit:
#    anything needing PRECISE recall of early details, or exact state
#    across many tracked variables -- a summary is lossy by design.
# ---------------------------------------------------------------------------
