"""
01_hello_claude.py -- The "Hello, World!" of the Claude API.

Nine lines of real work. Send one sentence, print what comes back.

Run it:   python 01_hello_claude.py
"""

import anthropic

# STEP 1: Build a client.
# Notice the empty parentheses. The SDK quietly reads ANTHROPIC_API_KEY from
# your environment, so you don't paste your secret key into the source code.
# (You COULD write Anthropic(api_key="sk-ant-..."), but please don't -- that
# key ends up in git, in screenshots, and eventually in somebody else's hands.)
client = anthropic.Anthropic()

# STEP 2: Send a message.
# Three arguments are required, every single time:
#   model      -- which Claude answers you
#   max_tokens -- a hard ceiling on the reply length (a safety valve)
#   messages   -- the conversation, as a list of dictionaries
message = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=200,
    messages=[
        {"role": "user", "content": "Say hello to Siva in exactly one sentence."}
    ],
)

# STEP 3: Print the reply.
# message.content is a LIST of blocks, not a string. The first block of a
# plain text answer is the text. More on this in 02_unpack_response.py.
print(message.content[0].text)
