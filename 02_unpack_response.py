"""
02_unpack_response.py -- What did the API actually hand you back?

Script 01 printed one line and hid everything else. That "everything else" is
where the certification questions live, so let's open the box and look inside.

Run it:   python 02_unpack_response.py
"""

import anthropic

client = anthropic.Anthropic()

message = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=200,
    messages=[
        {"role": "user", "content": "Name the three primary colors. Just the names."}
    ],
)

# ---------------------------------------------------------------------------
# The whole object, raw. Ugly, but honest.
# ---------------------------------------------------------------------------
print("=" * 60)
print("THE RAW OBJECT")
print("=" * 60)
print(message)

# ---------------------------------------------------------------------------
# Now the useful fields, one at a time.
# ---------------------------------------------------------------------------
print()
print("=" * 60)
print("FIELD BY FIELD")
print("=" * 60)

print("id           :", message.id)            # unique ID for this response
print("type         :", message.type)          # always "message"
print("role         :", message.role)          # always "assistant"
print("model        :", message.model)         # which model actually answered
print("stop_reason  :", message.stop_reason)   # WHY Claude stopped talking
print("stop_sequence:", message.stop_sequence)

# ---------------------------------------------------------------------------
# content is a LIST. This trips up everybody once.
# ---------------------------------------------------------------------------
print()
print("content is a", type(message.content).__name__, "with",
      len(message.content), "block(s)")

for i, block in enumerate(message.content):
    print(f"  block[{i}].type = {block.type!r}")
    if block.type == "text":
        print(f"  block[{i}].text = {block.text!r}")

# The safe, grown-up way to pull the text out -- it survives responses that
# contain thinking blocks or tool-use blocks mixed in with the text.
answer = "".join(b.text for b in message.content if b.type == "text")
print()
print("Extracted answer:", answer)

# ---------------------------------------------------------------------------
# usage -- this is your bill. Learn to read it.
# ---------------------------------------------------------------------------
print()
print("=" * 60)
print("USAGE (what you pay for)")
print("=" * 60)
print("input_tokens :", message.usage.input_tokens)
print("output_tokens:", message.usage.output_tokens)

# Sonnet 5 list price: $2 per million input tokens, $10 per million output.
cost = (message.usage.input_tokens / 1_000_000) * 2.00 + \
       (message.usage.output_tokens / 1_000_000) * 10.00
print(f"approx cost  : ${cost:.8f}")

# ---------------------------------------------------------------------------
# About stop_reason -- worth memorizing:
#   "end_turn"      Claude finished naturally. Normal, healthy.
#   "max_tokens"    You cut it off mid-sentence. Raise max_tokens.
#   "stop_sequence" It hit a string you told it to stop at.
#   "tool_use"      It wants you to run a tool and send the result back.
# ---------------------------------------------------------------------------
if message.stop_reason == "max_tokens":
    print("\nWARNING: reply was truncated. Increase max_tokens.")
