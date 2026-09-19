"""
06_error_handling.py -- What to do when it breaks.

Networks fail. Keys expire. Rate limits bite. Production code catches these
specific exceptions instead of a bare 'except:'. Certification questions love
asking which error means what, so the mapping is worth memorizing.

Run it:   python 06_error_handling.py
"""

import anthropic

client = anthropic.Anthropic()


def ask_safely(prompt, model="claude-sonnet-5"):
    """Call Claude and return the text, or a readable error string."""
    try:
        message = client.messages.create(
            model=model,
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    # ---- Most specific exceptions first. Order matters. -------------------

    except anthropic.AuthenticationError:
        # HTTP 401 -- your key is missing, wrong, or revoked.
        return "ERROR: Bad or missing API key. Check ANTHROPIC_API_KEY."

    except anthropic.PermissionDeniedError:
        # HTTP 403 -- valid key, but not allowed to do this.
        return "ERROR: Your key isn't permitted to use that resource."

    except anthropic.NotFoundError:
        # HTTP 404 -- usually a typo in the model name.
        return f"ERROR: Model {model!r} not found. Check the spelling."

    except anthropic.RateLimitError:
        # HTTP 429 -- too many requests, or out of credit.
        return "ERROR: Rate limited. Wait and retry with backoff."

    except anthropic.BadRequestError as e:
        # HTTP 400 -- your request itself is malformed. Read the message.
        return f"ERROR: Malformed request -- {e}"

    except anthropic.APIConnectionError:
        # Never reached the server at all. Wi-Fi, DNS, firewall, VPN.
        return "ERROR: Could not reach the API. Check your connection."

    except anthropic.APIStatusError as e:
        # Catch-all for any other non-2xx response (500s, etc.)
        return f"ERROR: API returned status {e.status_code}."


# ---- Test 1: the happy path ----------------------------------------------
print("TEST 1 -- valid request")
print(ask_safely("Reply with just the word: working"))
print()

# ---- Test 2: deliberately wrong model name -------------------------------
# Fails on purpose so you can see NotFoundError fire.
print("TEST 2 -- bad model name (expected to fail)")
print(ask_safely("Hello?", model="claude-does-not-exist-9"))
print()

# ---------------------------------------------------------------------------
# BONUS: the SDK already retries transient failures for you. You can tune it:
#
#   client = anthropic.Anthropic(max_retries=5, timeout=30.0)
#
# Default is 2 retries with exponential backoff on 408/409/429/5xx.
# You rarely need to hand-roll a retry loop.
# ---------------------------------------------------------------------------
