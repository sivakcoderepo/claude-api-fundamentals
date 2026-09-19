"""
05_streaming.py -- Making it feel fast.

With messages.create() you wait in silence, then the whole answer arrives at
once. With streaming, text appears word by word as Claude produces it. Same
total time; feels far better.

Run it:   python 05_streaming.py
"""

import anthropic

client = anthropic.Anthropic()

print("Claude: ", end="", flush=True)

# 'with' handles opening and closing the network stream for you.
with client.messages.stream(
    model="claude-sonnet-5",
    max_tokens=400,
    messages=[
        {"role": "user",
         "content": "Explain what an API is to a curious 10-year-old. "
                    "About 100 words."}
    ],
) as stream:
    # text_stream yields little chunks of text as they arrive.
    for chunk in stream.text_stream:
        # end=""     -> don't add a newline after each chunk
        # flush=True -> push it to the screen NOW, don't buffer it
        # Drop flush=True and you'll see nothing until the very end. Try it.
        print(chunk, end="", flush=True)

print()   # tidy newline at the end

# ---------------------------------------------------------------------------
# After the stream finishes you can still get the assembled message, with
# usage numbers and stop_reason, exactly like the non-streaming version:
# ---------------------------------------------------------------------------
final = stream.get_final_message()
print()
print("stop_reason :", final.stop_reason)
print("output_tokens:", final.usage.output_tokens)
