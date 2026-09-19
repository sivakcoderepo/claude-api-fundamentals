"""
03_system_prompt.py -- Telling Claude WHO to be.

The system prompt sets role, tone, and rules. It is NOT a message in the
messages list -- it's its own top-level parameter. This is one of the most
commonly missed details on certification questions, so look closely.

Same question asked twice, two different personalities.

Run it:   python 03_system_prompt.py
"""

import anthropic

client = anthropic.Anthropic()

QUESTION = "What is a Python list?"


def ask(system_prompt, label):
    """Ask QUESTION with a given system prompt and print the result."""
    message = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=300,
        system=system_prompt,          # <-- top level, NOT inside messages
        messages=[
            {"role": "user", "content": QUESTION}
        ],
    )
    print("-" * 60)
    print(label)
    print("-" * 60)
    print(message.content[0].text)
    print()


# Personality 1: patient teacher
ask(
    "You are a patient beginner-programming teacher. Explain in plain "
    "English, use one everyday analogy, and keep it under 60 words.",
    "PERSONA A: The friendly teacher",
)

# Personality 2: terse reference manual
ask(
    "You are a terse technical reference. Answer in a single sentence. "
    "No analogies, no pleasantries.",
    "PERSONA B: The reference manual",
)

# ---------------------------------------------------------------------------
# THE POINT: the user message never changed. Only 'system' changed.
#
# Common mistake to avoid:
#     messages=[{"role": "system", "content": "..."}]   # <-- WRONG
# There is no "system" role in the Claude Messages API. Only "user" and
# "assistant" are valid roles. (If you've used other providers, this is the
# habit you have to unlearn.)
# ---------------------------------------------------------------------------
