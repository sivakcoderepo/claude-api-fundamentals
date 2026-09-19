"""
04_multi_turn_chat.py -- A real (tiny) chatbot in ~30 lines.

THE BIG IDEA, and it surprises everyone the first time:
The API has NO MEMORY. Every call is a blank slate. If you want Claude to
remember what was said two turns ago, YOU have to mail the whole transcript
back with every request.

So a conversation is just a Python list that keeps growing:
    [user, assistant, user, assistant, user, ...]

Note the alternation. user and assistant must take turns, and the list must
END on a user message when you call the API.

Run it:   python 04_multi_turn_chat.py
Type 'quit' to leave.
"""

import anthropic

client = anthropic.Anthropic()

# This list IS the memory. Nothing magic about it.
conversation = []

print("Chat with Claude. Type 'quit' to exit.\n")

while True:
    # ---- Get the human's turn -------------------------------------------
    user_text = input("You: ").strip()

    if user_text.lower() in ("quit", "exit", "q"):
        print("Bye.")
        break

    if not user_text:          # they just hit Enter -- don't waste an API call
        continue

    # Append the user's turn to the transcript.
    conversation.append({"role": "user", "content": user_text})

    # ---- Send the ENTIRE transcript, not just the new line ---------------
    message = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=500,
        system="You are a concise assistant. Keep replies under 80 words.",
        messages=conversation,          # <-- the whole history goes every time
    )

    reply = message.content[0].text
    print("Claude:", reply)
    print(f"        [{message.usage.input_tokens} in / "
          f"{message.usage.output_tokens} out tokens]\n")

    # ---- Append Claude's turn so it remembers next time ------------------
    # Forget this line and Claude develops amnesia -- a classic bug.
    conversation.append({"role": "assistant", "content": reply})

# ---------------------------------------------------------------------------
# Try this to prove the point: ask "What's my name?", tell it "Siva", then
# ask "What's my name?" again. It remembers -- because the list remembers.
#
# Then comment out the last append() and run the same experiment. Amnesia.
#
# Also watch input_tokens climb with every turn. That's the whole transcript
# being re-read and re-billed each round. Long chats get expensive; this is
# exactly the problem prompt caching solves.
# ---------------------------------------------------------------------------
