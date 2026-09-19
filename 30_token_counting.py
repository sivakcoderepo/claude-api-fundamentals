"""
30_token_counting.py -- Domain 5: know the size before you pay for it.

Every script so far has discovered token counts AFTER the call, from
usage. The token counting endpoint (/v1/messages/count_tokens) answers
the same question BEFORE you send anything -- same request shape as
messages.create (system, messages, tools, images, PDFs all supported),
but it returns just a count instead of running the model. It's free and
has its own separate rate limit from message creation.

Run it:   python 30_token_counting.py
"""

import anthropic

client = anthropic.Anthropic()

long_system_prompt = (
    "You are a customer support assistant for a SaaS analytics platform. "
    "You have access to the following product areas: dashboards, alerts, "
    "data connectors, and the reporting API. Always ask clarifying "
    "questions before troubleshooting, and never guess at account-specific "
    "configuration you cannot see."
)

tools = [{
    "name": "lookup_account",
    "description": "Look up account configuration by account ID.",
    "input_schema": {
        "type": "object",
        "properties": {"account_id": {"type": "string"}},
        "required": ["account_id"],
    },
}]

# ---------------------------------------------------------------------------
# 1. COUNT BEFORE SENDING -- exact same shape as a real request, minus
# max_tokens (there's no response to cap). Free, and doesn't touch your
# message-creation rate limit.
# ---------------------------------------------------------------------------
count = client.messages.count_tokens(
    model="claude-sonnet-5",
    system=long_system_prompt,
    tools=tools,
    messages=[{"role": "user", "content": "My dashboard isn't loading, account ID acct_9284."}],
)
print("Estimated input tokens:", count.input_tokens)
print()

# ---------------------------------------------------------------------------
# 2. USE IT TO MAKE A ROUTING DECISION -- a realistic use case: pick a
# smaller model when the prompt is small, since there's nothing to lose
# from a bigger model's context budget in that case, or flag when a
# request is approaching a self-imposed budget before you ever send it.
# ---------------------------------------------------------------------------
BUDGET = 500
if count.input_tokens > BUDGET:
    print(f"Over budget ({count.input_tokens} > {BUDGET}) -- would trim context here.")
else:
    print(f"Within budget ({count.input_tokens} <= {BUDGET}) -- safe to send as-is.")

# ---------------------------------------------------------------------------
# 3. THE TOKENIZER CHANGED -- same text, different model generation, does
# NOT give you the same count. Claude 4.7+ models (and Fable 5 / Mythos 5)
# use a newer tokenizer that produces roughly 30% MORE tokens for the same
# input than earlier models. Prove it by counting identical content under
# two different model tokenizers:
# ---------------------------------------------------------------------------
sample_text = "The quick brown fox jumps over the lazy dog, repeatedly, in a long paragraph about nothing in particular, just to have enough text to make a measurable difference between tokenizers."

count_sonnet5 = client.messages.count_tokens(
    model="claude-sonnet-5",
    messages=[{"role": "user", "content": sample_text}],
)
print()
print(f"Same text under claude-sonnet-5 tokenizer: {count_sonnet5.input_tokens} tokens")
print("(Counting the same text against claude-opus-4-8 or an earlier-generation")
print(" model here would very likely return a noticeably different number --")
print(" always recount against the model you actually plan to use.)")

# ---------------------------------------------------------------------------
# Facts worth having exact for the exam:
#
# 1. The count is an ESTIMATE, not a guarantee. The docs are explicit that
#    the actual input tokens billed when you really send the message can
#    differ by a small amount. Don't build hard-cliff logic that assumes
#    exact equality with the real bill.
#
# 2. Token counts can include tokens Anthropic adds automatically for
#    system-level optimizations -- you are NOT billed for those. The
#    count you see may be slightly higher than what you're charged.
#
# 3. Server tool counts (web search, etc.) only reflect the FIRST sampling
#    call -- multi-step agentic tool loops aren't fully represented by a
#    single count_tokens call.
#
# 4. Thinking blocks: PREVIOUS assistant-turn thinking blocks are ignored
#    by count_tokens and don't count toward the estimate. CURRENT-turn
#    thinking (if you pass one in the request you're counting) does
#    count. This mirrors the real billing behavior on models that strip
#    old thinking blocks (script 29 / the context-windows doc).
#
# 5. Rate limits for counting are separate from message-creation limits
#    (2,000/4,000/8,000 RPM by usage tier) -- burning through count_tokens
#    calls never eats into your actual generation quota.
# ---------------------------------------------------------------------------
