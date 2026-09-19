"""
34_stop_reasons.py -- Domain 5: one field, seven meanings, seven different
correct responses.

Every response you've gotten across all 33 prior scripts has carried a
stop_reason you mostly ignored. Reliability starts with actually
branching on it: end_turn and tool_use need very different handling than
max_tokens or a refusal, and treating them the same is where "my agent
silently returned garbage" bugs come from.

Run it:   python 34_stop_reasons.py
"""

import anthropic

client = anthropic.Anthropic()


def handle_response(response):
    """A dispatch table over stop_reason -- the shape the exam wants you
    to reach for by default, instead of only ever checking response.content."""
    if response.stop_reason == "end_turn":
        return next(b.text for b in response.content if b.type == "text")
    elif response.stop_reason == "max_tokens":
        text = next((b.text for b in response.content if b.type == "text"), "")
        return f"{text}\n\n[TRUNCATED -- hit max_tokens, not a natural stop]"
    elif response.stop_reason == "stop_sequence":
        return f"[stopped at custom sequence: {response.stop_sequence!r}]"
    elif response.stop_reason == "tool_use":
        names = [b.name for b in response.content if b.type == "tool_use"]
        return f"[Claude wants to call: {names} -- run them, don't treat this as final text]"
    elif response.stop_reason == "pause_turn":
        return "[server tool loop paused mid-work -- resend response.content as-is to continue]"
    elif response.stop_reason == "refusal":
        category = response.stop_details.category if response.stop_details else None
        return f"[Claude declined -- category={category!r}. See script 35 for fallback.]"
    elif response.stop_reason == "model_context_window_exceeded":
        text = next((b.text for b in response.content if b.type == "text"), "")
        return f"{text}\n\n[TRUNCATED -- hit the context window, not max_tokens]"
    else:
        return f"[unrecognized stop_reason: {response.stop_reason!r}]"


# ---------------------------------------------------------------------------
# 1. end_turn -- the boring, common case.
# ---------------------------------------------------------------------------
r1 = client.messages.create(
    model="claude-sonnet-5", max_tokens=100,
    messages=[{"role": "user", "content": "Say hello in one short sentence."}],
)
print("end_turn case:", handle_response(r1))
print()

# ---------------------------------------------------------------------------
# 2. max_tokens -- deliberately starve it to force truncation.
# ---------------------------------------------------------------------------
r2 = client.messages.create(
    model="claude-sonnet-5", max_tokens=8,
    messages=[{"role": "user", "content": "Explain the history of the Roman Empire in detail."}],
)
print("max_tokens case:", handle_response(r2))
print()

# ---------------------------------------------------------------------------
# 3. stop_sequence -- give Claude a string to stop AT.
# ---------------------------------------------------------------------------
r3 = client.messages.create(
    model="claude-sonnet-5", max_tokens=200,
    stop_sequences=["###"],
    messages=[{"role": "user", "content": "Count from 1 to 20, then write ### and keep going to 40."}],
)
print("stop_sequence case:", handle_response(r3))
print()

# ---------------------------------------------------------------------------
# 4. tool_use -- Claude asking, not answering.
# ---------------------------------------------------------------------------
r4 = client.messages.create(
    model="claude-sonnet-5", max_tokens=200,
    tools=[{
        "name": "get_time",
        "description": "Get the current time in a given city.",
        "input_schema": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
    }],
    messages=[{"role": "user", "content": "What time is it in Tokyo?"}],
)
print("tool_use case:", handle_response(r4))

# ---------------------------------------------------------------------------
# Facts worth having exact for the exam -- the two distinctions people
# most often blur:
#
# 1. STOP REASONS ARE NOT ERRORS. Every case above is a normal HTTP 200
#    with valid response content. A "refusal" and a rate-limit 429 look
#    NOTHING alike in code: one is `response.stop_reason == "refusal"`
#    inside a try block that succeeded, the other is an exception you
#    catch. Conflating the two means your error-rate monitoring never
#    sees refusals (they don't show up as errors), and your stop_reason
#    handling never sees a 500 (it never got a response object at all).
#
# 2. tool_use vs. pause_turn are easy to mix up because both involve
#    server activity mid-turn, but you continue them completely
#    differently:
#      - tool_use: YOU send tool_result blocks for each tool_use block.
#      - pause_turn: you send the ENTIRE response.content back AS-IS,
#        with no tool_result wrapping -- it's the server's own iteration
#        limit (default 10) on things like web_search, not a request for
#        you to do anything.
#    A response waiting on a CLIENT tool never has stop_reason
#    "pause_turn" -- that specific value is reserved for the server-tool
#    iteration-limit case.
#
# 3. max_tokens vs. model_context_window_exceeded look identical in
#    effect (truncated output) but mean different things: max_tokens
#    means YOUR ceiling was the limiting factor; model_context_window_
#    exceeded means the MODEL's window was the limiting factor even
#    though you asked for more. Distinguishing them tells you whether
#    raising max_tokens would even help (it wouldn't, in the second
#    case).
#
# 4. Streaming: stop_reason is null in message_start, appears in
#    message_delta, and is absent from every other event type. Don't
#    check it until you see message_delta.
# ---------------------------------------------------------------------------
