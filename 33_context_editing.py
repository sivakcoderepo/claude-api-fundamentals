"""
33_context_editing.py -- Domain 5: surgical clearing instead of full
summarization.

Compaction (script 32) replaces old content with a summary -- good for
general long conversations, but heavy-handed for one common agentic
shape: a tool-use loop where OLD tool results (yesterday's file
contents, a search result from 10 steps ago) are simply dead weight once
Claude has already used them. Context editing's `clear_tool_uses` clears
just those, in place, keeping everything else -- including Claude's
original tool CALLS -- untouched.

Also a BETA feature: needs the context-management-2025-06-27 header.

Run it:   python 33_context_editing.py
"""

import anthropic

client = anthropic.Anthropic()

# A tool that returns a sizable chunk of "file content" each call -- a
# stand-in for the kind of tool result that piles up fast in a real
# coding agent (reading file after file).
tools = [{
    "name": "read_file",
    "description": "Read the contents of a file by path.",
    "input_schema": {
        "type": "object",
        "properties": {"path": {"type": "string"}},
        "required": ["path"],
    },
}]

FAKE_FILE_CONTENT = "def process(x):\n    return x * 2\n" * 200  # bulky on purpose

messages = [{
    "role": "user",
    "content": "Read config.py, utils.py, and main.py, then tell me in one "
               "sentence what kind of project this looks like.",
}]

kwargs = dict(
    betas=["context-management-2025-06-27"],
    model="claude-opus-5",
    max_tokens=1024,
    tools=tools,
    context_management={
        "edits": [{
            "type": "clear_tool_uses_20250919",
            # Small on purpose so this short demo has a real chance of
            # triggering it -- production agents typically use the
            # 100,000-token default instead.
            "trigger": {"type": "input_tokens", "value": 3000},
            "keep": {"type": "tool_uses", "value": 1},  # keep only the newest
            "clear_at_least": {"type": "input_tokens", "value": 500},
        }]
    },
)

# A minimal manual tool loop (see script 10 for the general pattern) --
# just enough iterations to accumulate a few large tool results.
for _ in range(4):
    response = client.beta.messages.create(messages=messages, **kwargs)
    messages.append({"role": "assistant", "content": response.content})

    applied = getattr(response, "context_management", None)
    if applied and applied.applied_edits:
        for edit in applied.applied_edits:
            print(f"[cleared {edit.cleared_tool_uses} old tool result(s), "
                  f"~{edit.cleared_input_tokens} tokens]")

    if response.stop_reason != "tool_use":
        print()
        print("Final answer:", next(b.text for b in response.content if b.type == "text"))
        break

    tool_results = []
    for block in response.content:
        if block.type == "tool_use":
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": FAKE_FILE_CONTENT,
            })
    messages.append({"role": "user", "content": tool_results})

# ---------------------------------------------------------------------------
# Facts worth having exact for the exam:
#
# 1. Context editing happens BEFORE the prompt reaches Claude, applied
#    server-side. Your CLIENT-side messages list stays the full,
#    unmodified history the whole time -- you never need to sync a
#    trimmed copy back. This is the same "server does the work, you keep
#    your own full record" shape as compaction.
#
# 2. By default only the tool RESULT is cleared -- Claude's original tool
#    CALL (the input it sent) stays visible, replaced result gets
#    placeholder text. Set clear_tool_inputs: true if you want the call
#    parameters gone too.
#
# 3. clear_at_least matters for prompt caching: clearing invalidates the
#    cached prefix at that point, so a clear that only removes a handful
#    of tokens can cost more in cache-write overhead than it saves.
#    clear_at_least guarantees a clearing pass is only applied when it
#    frees at least that many tokens -- otherwise the strategy is skipped
#    entirely for that request.
#
# 4. exclude_tools protects specific tools from ever being cleared --
#    useful for a tool whose result Claude needs to reference throughout
#    the whole task, not just right after it runs.
#
# 5. Two strategies combine in one request: clear_thinking_20251015 (for
#    thinking blocks) and clear_tool_uses_20250919 (for tool results) can
#    both be in the edits array -- but clear_thinking MUST be listed
#    first when both are present.
#
# 6. This is a narrower tool than compaction, on purpose. The docs frame
#    compaction as the primary, general-purpose strategy and context
#    editing as what you reach for when you need FINER-GRAINED control
#    over exactly what gets cleared -- not a replacement for compaction,
#    a complement to it.
# ---------------------------------------------------------------------------
