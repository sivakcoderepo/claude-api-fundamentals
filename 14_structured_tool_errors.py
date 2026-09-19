"""
14_structured_tool_errors.py -- Domain 2: structured error responses.

Every script so far assumed the tool WORKS. Real tools fail: bad input,
not found, rate limited, a downstream service is down. The exam guide
specifically calls out "structured error responses (with errorCategory,
isRetryable, human-readable messages)" -- this script builds exactly that
pattern.

Two ingredients:
  1. `is_error: true` on the tool_result block -- an API-level flag telling
     Claude "this call failed," so it doesn't treat the content as a normal
     answer.
  2. A structured JSON payload as the `content` string -- your OWN
     convention, not an API feature, that gives Claude (and your own
     logging) enough detail to react sensibly: what category of failure,
     whether retrying makes sense, and a message safe to relay to a user.

Run it:   python 14_structured_tool_errors.py
"""

import json

import anthropic

client = anthropic.Anthropic()

tools = [
    {
        "name": "charge_payment",
        "description": (
            "Charge a customer's saved payment method for a given amount in "
            "USD. Use this only after the customer has explicitly confirmed "
            "the purchase. Returns a structured result describing whether "
            "the charge succeeded or failed, and why."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string"},
                "amount_usd": {"type": "number"},
            },
            "required": ["customer_id", "amount_usd"],
        },
    }
]


def structured_error(category, message, is_retryable):
    """
    Build the JSON payload that goes INSIDE the tool_result's content.
    This shape -- category / message / isRetryable -- is not an Anthropic
    API field. It's a convention you design and Claude reads like any other
    text. Keep it consistent across every tool in your project so Claude
    (and your own code, if it ever inspects a logged tool_result) can
    handle failures the same way everywhere.
    """
    return json.dumps({
        "success": False,
        "errorCategory": category,   # machine-readable: what KIND of failure
        "isRetryable": is_retryable, # should the caller try again?
        "message": message,          # human-readable: safe to show a user
    })


def charge_payment(customer_id, amount_usd):
    """
    A FAKE payment charger that deliberately fails in different, realistic
    ways depending on input -- so you can see each error category fire.
    """
    if amount_usd <= 0:
        # Bad input. Retrying with the SAME input will never work --
        # the caller (Claude) needs to ask for a corrected amount instead.
        return structured_error(
            category="invalid_input",
            message=f"Amount must be positive; got ${amount_usd}.",
            is_retryable=False,
        ), True   # (payload, is_error)

    if customer_id == "cust_unknown":
        return structured_error(
            category="not_found",
            message=f"No customer found with id {customer_id!r}.",
            is_retryable=False,
        ), True

    if customer_id == "cust_ratelimited":
        # Transient. The SAME call might succeed a moment later.
        return structured_error(
            category="rate_limited",
            message="Payment provider is rate limiting requests. Try again shortly.",
            is_retryable=True,
        ), True

    # Success path -- also structured, for consistency.
    return json.dumps({
        "success": True,
        "transaction_id": "txn_8842",
        "amount_charged_usd": amount_usd,
    }), False


def run_agent(user_message, max_iterations=6):
    messages = [{"role": "user", "content": user_message}]

    for iteration in range(1, max_iterations + 1):
        print(f"--- iteration {iteration} ---")
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=1024,
            tools=tools,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")

        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue

            print(f"  calling charge_payment({block.input})")
            payload, is_error = charge_payment(**block.input)
            print(f"  -> is_error={is_error}  payload={payload}")

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": payload,
                "is_error": is_error,     # <-- the API-level error flag
            })

        messages.append({"role": "user", "content": tool_results})

    return "Gave up after too many iterations."


# ---------------------------------------------------------------------------
# Three runs, three different failure categories. Watch how Claude's FINAL
# answer differs depending on isRetryable and errorCategory -- that's the
# entire point of structuring the payload instead of just returning a flat
# error string like "charge failed."
# ---------------------------------------------------------------------------
print("=" * 60)
print("RUN 1: invalid input (not retryable)")
print("=" * 60)
print(run_agent("Charge customer cust_1234 negative fifty dollars."))

print()
print("=" * 60)
print("RUN 2: unknown customer (not retryable)")
print("=" * 60)
print(run_agent("Charge customer cust_unknown $20."))

print()
print("=" * 60)
print("RUN 3: rate limited (retryable)")
print("=" * 60)
print(run_agent("Charge customer cust_ratelimited $20."))

# ---------------------------------------------------------------------------
# THE POINT:
#
# is_error=True alone just tells Claude "this failed" -- Claude has to guess
# WHY and WHETHER TO RETRY from whatever string you put in content. A flat
# message like "Error: charge failed" gives it nothing to reason with. The
# structured payload -- errorCategory + isRetryable + message -- gives
# Claude (and any human reading your logs) the same three answers every
# tool failure needs: what kind of problem is this, is it worth trying
# again, and what can I safely tell the user. Multiply this across a real
# system with a dozen tools and this consistency is what keeps an agent's
# error handling predictable instead of ad hoc per tool.
# ---------------------------------------------------------------------------
