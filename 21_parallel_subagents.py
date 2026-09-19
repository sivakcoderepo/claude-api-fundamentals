"""
21_parallel_subagents.py -- Domain 1: running subagents at the same time,
not one after another.

Look back at 12_subagent_spawn.py's parent loop:

    for block in response.content:
        if block.type == "tool_use":
            output = func(**block.input)     # <-- runs, waits, THEN next one

That `for` loop is SEQUENTIAL. If Claude asks for two subagents in one
turn (parallel tool use -- multiple tool_use blocks in a single response),
your code still ran them one at a time: subagent 1 finishes completely
before subagent 2 even starts. Each subagent call is mostly WAITING on a
network response, not doing CPU work -- which makes this an easy win:
run them concurrently instead, and total wall-clock time drops from
"sum of all of them" to roughly "the slowest one."

This script uses Python's ThreadPoolExecutor. Threads are the right tool
here specifically because each subagent call spends nearly all its time
blocked on network I/O (waiting for the Claude API to respond) -- Python
releases the GIL during that wait, so multiple threads really do make
progress at once, even though Python threads can't run CPU-bound code
in parallel.

Run it:   python 21_parallel_subagents.py
"""

import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import anthropic

client = anthropic.Anthropic()


def research_subagent(topic):
    """Same shape as script 12's subagent -- one topic in, one summary out."""
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=200,
        system="Answer in one short sentence.",
        messages=[{"role": "user", "content": f"One interesting fact about {topic}."}],
    )
    return "".join(b.text for b in response.content if b.type == "text")


TOPICS = ["Mars", "the Moon", "Jupiter", "Saturn's rings"]


def run_sequential():
    start = time.time()
    results = []
    for topic in TOPICS:
        results.append((topic, research_subagent(topic)))
    elapsed = time.time() - start
    return results, elapsed


def run_parallel():
    start = time.time()
    results = []
    # max_workers=len(TOPICS): one thread per subagent call, so all four
    # requests are in flight at the same time instead of queued up.
    with ThreadPoolExecutor(max_workers=len(TOPICS)) as executor:
        # Submit every call up front. Each .submit() starts the thread
        # immediately and hands back a Future -- a placeholder for a
        # result that doesn't exist yet.
        future_to_topic = {
            executor.submit(research_subagent, topic): topic for topic in TOPICS
        }
        # as_completed() yields each Future the MOMENT it finishes, in
        # whatever order they actually complete -- not the order you
        # submitted them in. That's the point: no more waiting on the
        # slowest one before even starting the next.
        for future in as_completed(future_to_topic):
            topic = future_to_topic[future]
            results.append((topic, future.result()))
    elapsed = time.time() - start
    return results, elapsed


print("=" * 60)
print("SEQUENTIAL: one subagent call at a time")
print("=" * 60)
seq_results, seq_time = run_sequential()
for topic, summary in seq_results:
    print(f"  {topic}: {summary}")
print(f"\nSequential total: {seq_time:.2f}s")

print()
print("=" * 60)
print("PARALLEL: all four subagent calls in flight at once")
print("=" * 60)
par_results, par_time = run_parallel()
for topic, summary in par_results:
    print(f"  {topic}: {summary}")
print(f"\nParallel total: {par_time:.2f}s")

print()
print(f"Speedup: {seq_time / par_time:.1f}x")

# ---------------------------------------------------------------------------
# Expect something like 3-4x on 4 topics -- not exactly 4x, because there's
# always some fixed overhead (thread startup, connection setup) that
# doesn't parallelize. The bigger TOPICS gets, the closer to a straight-
# line speedup you'll see, since the fixed overhead gets amortized while
# the network-wait time (the part that actually parallelizes) dominates.
#
# WHEN THIS APPLIES, for the exam: only when the subagent calls are
# INDEPENDENT of each other -- none of them needs another one's result to
# start. Mars and the Moon don't depend on each other here. If subtask B
# needed subtask A's answer as input, you'd be back to sequential by
# necessity -- parallelizing dependent work produces wrong answers, not
# just no speedup. Check your task graph before reaching for threads.
# ---------------------------------------------------------------------------
