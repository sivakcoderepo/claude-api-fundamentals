# Domain 1: Agentic Architecture & Orchestration (27% of the exam)

Five scripts, smallest first. This is the biggest single domain on the
Claude Certified Architect – Foundations exam, and it's really one idea
(the tool-use round trip) repeated and composed in different shapes.

Setup is the same as the Topic 1 lessons — see `README.md` for venv and
API key instructions. All scripts need `ANTHROPIC_API_KEY` set.

---

## The lessons

| File | The one new idea |
|---|---|
| `08_one_tool_call.py` | Claude can *request* a tool call. It cannot run one. |
| `09_the_round_trip.py` | Running the tool yourself and reporting back closes the loop. |
| `10_the_agentic_loop.py` | Wrap the round trip in a `while`/`for` — this *is* "an agent." |
| `11_session_state.py` | Three kinds of state: conversation, application, budget — kept separate. |
| `12_subagent_spawn.py` | A "subagent" is a tool whose implementation is another whole agentic loop. |

Run each with `python <filename>`.

---

## The one idea everything else builds on

Claude never touches the real world. Every "action" Claude takes is really
just a structured request — a `tool_use` block saying *"please run this
function, with these arguments."* Your code is the one with hands. It runs
the function, and hands the result back as a `tool_result`.

```
You: "What's the weather in SF?"
Claude: "I'd like to call get_weather(location='San Francisco, CA')"   <- tool_use
You:   [actually call it]
You: "Here's what it returned: 15°C, cloudy"                          <- tool_result
Claude: "It's 15°C and cloudy in San Francisco."                       <- final text
```

That four-line exchange is the entire mechanism. Multi-agent systems,
subagents, and orchestration are all this same exchange, nested or chained.

---

## Reading `stop_reason`

This one field drives every loop in these scripts.

| `stop_reason` | Meaning | What you do |
|---|---|---|
| `"end_turn"` | Claude is done talking | Exit the loop, show the answer |
| `"tool_use"` | Claude wants a tool run | Run it, send back a `tool_result`, call again |
| `"max_tokens"` | Reply got cut off | Raise `max_tokens`, don't treat as done |
| `"stop_sequence"` | Hit a string you configured | Exit, same as `end_turn` |

The agentic loop in `10_the_agentic_loop.py` is, structurally, just:

```python
while response.stop_reason == "tool_use":
    # run whatever tools were requested, send results back, ask again
```

Everything else in the script is bookkeeping around that one line.

---

## Four things that bite beginners here

**1. Tool results are sent with `role: "user"`, not `role: "tool"`.**

There is no `"tool"` role in the Messages API, same as there's no
`"system"` role in the messages list. A `tool_result` block is wrapped in
a `user` message:

```python
messages.append({
    "role": "user",
    "content": [{"type": "tool_result", "tool_use_id": block.id, "content": output}],
})
```

**2. `tool_use_id` must match exactly.**

Claude can request several tools in one turn (parallel tool use). Each
`tool_use` block gets its own `id`; each `tool_result` you send back must
carry the matching `tool_use_id`, or Claude can't tell which answer goes
with which question.

**3. A turn can mix text and tool_use blocks.**

Don't assume `response.content[0]` is the tool call. Search for it:

```python
tool_use_block = next(b for b in response.content if b.type == "tool_use")
```

**4. Always cap iterations.**

`for iteration in range(1, max_iterations + 1):` in scripts 10–12 isn't
decoration. A confused model, a buggy tool, or a tool that always fails
can loop forever and burn through your budget with no natural stopping
point. Every real agent framework has a version of this ceiling.

---

## Vocabulary check (exam terms mapped to code)

| Exam term | What it is in the scripts |
|---|---|
| "The agentic loop" | The `for`/`while` in `10_the_agentic_loop.py` |
| "Session state management" | The `Session` class in `11_session_state.py` — conversation state, app state, and budget state, kept as separate concerns |
| "Subagent spawning" | `research_subagent()` in `12_subagent_spawn.py` — a tool implemented as its own independent agentic loop |
| "Task decomposition" | The *decision* to split "research Mars and the Moon" into a delegated call per topic, rather than one giant prompt trying to do everything |
| "Multi-agent coordination" | The parent loop in `12_subagent_spawn.py` treating the subagent's tool-shaped interface as the coordination contract — the parent never sees the subagent's internal turns |

---

## Small experiments worth running

- In `10_the_agentic_loop.py`, print `iteration` and count how many round
  trips a two-tool question actually takes. It's decided by Claude, not
  your code — that's the difference between a script and an agent.
- In `11_session_state.py`, set `max_iterations=1` and rerun turn 2 (which
  needs two tool calls). Watch it fail with "too many iterations" —
  a live example of the reliability tradeoffs the exam asks about.
- In `12_subagent_spawn.py`, add a `print` inside `research_subagent` right
  before it returns, then compare what the SUBAGENT saw (`sub_messages`)
  against what the PARENT saw (`messages`). The subagent's tool call and
  lookup never appear in the parent's transcript — only the final sentence
  does. That's context isolation, made visible.

---

## Where this goes next

Two named topics from Domain 1 aren't built out yet:

- **Multi-agent coordination at scale** — running several subagents *in
  parallel* rather than one at a time, and merging their results
- **Task decomposition as a planning step** — having Claude itself propose
  the breakdown, rather than you hardcoding which subagent handles what

After that, Domain 2 (Tool Design & MCP Integration, 18%) picks up where
`12_subagent_spawn.py` leaves off: instead of a Python function, the tool
your agent calls becomes a real MCP server.

Say which one, and I'll build it the same way.

---

Sources: [Tool use with Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) · [The Claude Certified Architect Exam: 5 Domains](https://dev.to/aws-builders/the-claude-certified-architect-exam-5-domains-6-scenarios-and-everything-you-need-to-know-4le3)
