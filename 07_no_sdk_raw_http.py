"""
07_no_sdk_raw_http.py -- The same call with no SDK at all.

The anthropic package is a convenience wrapper around one ordinary HTTPS POST.
Doing it by hand once removes all the mystery, and it explains why certain
things (like the version header) exist.

Needs:  pip install requests

Run it:   python 07_no_sdk_raw_http.py
"""

import json
import os

import requests

API_KEY = os.environ["ANTHROPIC_API_KEY"]   # KeyError here = key not set
URL = "https://api.anthropic.com/v1/messages"

# ---------------------------------------------------------------------------
# The three headers that matter:
#   x-api-key           your secret. NOT "Authorization: Bearer".
#   anthropic-version   pins the API contract so future changes don't break you
#   content-type        you're sending JSON
# ---------------------------------------------------------------------------
headers = {
    "x-api-key": API_KEY,
    "anthropic-version": "2023-06-01",
    "content-type": "application/json",
}

# The body is exactly the keyword arguments you passed to messages.create().
payload = {
    "model": "claude-sonnet-5",
    "max_tokens": 200,
    "messages": [
        {"role": "user", "content": "In one sentence: what is HTTP POST?"}
    ],
}

response = requests.post(URL, headers=headers, json=payload, timeout=60)

print("HTTP status:", response.status_code)
print()

if response.status_code == 200:
    data = response.json()          # a plain Python dict -- no SDK objects here

    print("--- full JSON ---")
    print(json.dumps(data, indent=2))

    print()
    print("--- just the text ---")
    # Dict access, not attribute access. This is what the SDK wraps for you:
    #   data["content"][0]["text"]   becomes   message.content[0].text
    print(data["content"][0]["text"])
else:
    print("Something went wrong:")
    print(response.text)

# ---------------------------------------------------------------------------
# Compare this file to 01_hello_claude.py. Identical result. The SDK saves you
# from managing headers, JSON encoding, retries, and dict-digging -- which is
# why you should use it. But now you know there's no magic underneath.
# ---------------------------------------------------------------------------
