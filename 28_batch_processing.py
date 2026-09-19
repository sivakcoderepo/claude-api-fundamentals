"""
28_batch_processing.py -- Domain 4: many requests, one asynchronous job,
50% off.

Every script so far sent one request and waited for one reply. That's
wrong for the "extract structured data from 50,000 support tickets"
shape of problem -- you don't need the answer in the next second, you
need all the answers, cheaply, eventually. The Message Batches API is
built for exactly that: submit a list of independent requests as one job,
poll until it's done, then stream results back matched by an ID you
chose.

This combines naturally with script 25 -- batch requests support
output_config.format, so you can get 50,000 guaranteed-valid JSON
extractions at half the per-token price of doing them one at a time.

Run it:   python 28_batch_processing.py
(Expect ~a few minutes real wall-clock time for the batch to finish --
most batches complete well under the 1-hour typical window, but this
script polls in a loop and will sit there running until it does.)
"""

import time

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

client = anthropic.Anthropic()

tickets = [
    ("ticket-101", "My export button does nothing when I click it."),
    ("ticket-102", "Could you add a way to export to CSV, not just PDF?"),
    ("ticket-103", "Billed twice this month, need a refund ASAP."),
]

# ---------------------------------------------------------------------------
# STEP 1: build the batch. Each entry needs a unique custom_id -- since
# results can come back in ANY order, custom_id is the only reliable way
# to match a result to the request that produced it.
# ---------------------------------------------------------------------------
requests = [
    Request(
        custom_id=custom_id,
        params=MessageCreateParamsNonStreaming(
            model="claude-sonnet-5",
            max_tokens=200,
            messages=[{
                "role": "user",
                "content": f"In one sentence, classify this support ticket "
                            f"as bug, feature_request, or billing: {text}",
            }],
        ),
    )
    for custom_id, text in tickets
]

batch = client.messages.batches.create(requests=requests)
print("Created batch:", batch.id, "-- status:", batch.processing_status)

# ---------------------------------------------------------------------------
# STEP 2: poll. processing_status starts "in_progress" and becomes "ended"
# once every request in the batch has a result -- succeeded, errored,
# canceled, or expired. A real production poller would back off (this
# uses a short sleep only because the demo batch is tiny).
# ---------------------------------------------------------------------------
while True:
    batch = client.messages.batches.retrieve(batch.id)
    print("status:", batch.processing_status, "--", batch.request_counts)
    if batch.processing_status == "ended":
        break
    time.sleep(10)

# ---------------------------------------------------------------------------
# STEP 3: stream results, matched back to your original tickets by
# custom_id -- NOT by position, since order isn't guaranteed.
# ---------------------------------------------------------------------------
results_by_id = {}
for result in client.messages.batches.results(batch.id):
    if result.result.type == "succeeded":
        text = result.result.message.content[0].text
        results_by_id[result.custom_id] = text
    else:
        results_by_id[result.custom_id] = f"[{result.result.type}]"

for custom_id, original_text in tickets:
    print(f"{custom_id}: {results_by_id.get(custom_id)}")

# ---------------------------------------------------------------------------
# Facts worth having exact for the exam:
#
# 1. Cost: everything in a batch is charged at 50% of standard per-token
#    pricing, input and output alike -- no separate "batch model," just a
#    discount on the same models.
#
# 2. Limits: up to 100,000 requests or 256 MB per batch, whichever hits
#    first. Results stay downloadable for 29 days after the batch was
#    CREATED (not after it finished) -- after that, the batch record
#    still exists but results are gone.
#
# 3. Almost everything composes with batching: vision, tool use (including
#    server tools), system prompts, multi-turn messages, extended
#    thinking, and structured outputs (output_config.format) all work
#    inside a batch request. What does NOT: stream=True (results come
#    back as one file, not a live stream), Fast mode, and Threads'
#    store/previous_thread_event_id.
#
# 4. Failure isolation: one bad request in a batch of 100,000 does not
#    fail the batch. It just resolves to result type "errored" for that
#    custom_id, and you aren't billed for it -- "canceled" and "expired"
#    results are also unbilled.
#
# 5. Prompt caching stacks with the batch discount, but cache hits are
#    best-effort (not guaranteed) since requests process concurrently --
#    the docs cite 30-98% hit rates depending on traffic pattern, so
#    identical cache_control blocks across every request in the batch
#    give you the best odds.
# ---------------------------------------------------------------------------
