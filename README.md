# Claude API Fundamentals, Bottom-Up

Thirty-five runnable Python scripts, in order. Each one adds exactly one new
idea on top of the last. No script introduces two concepts at once.

The goal isn't to pass an exam. It's that once you've built the mechanism
yourself, one small piece at a time, everything you read later about
"agentic AI" stops sounding like a new topic and starts sounding like a
variation on something you already understand.

## The one idea everything else builds on

Claude never touches the real world. Every "action" it takes is a
structured request — a `tool_use` block saying *"please run this function,
with these arguments."* Your code is the one with hands. It runs the
function and hands the result back as a `tool_result`.

```
You:    "What's the weather in SF?"
Claude: "I'd like to call get_weather(location='San Francisco, CA')"   <- tool_use
You:    [actually call it]
You:    "Here's what it returned: 15°C, cloudy"                       <- tool_result
Claude: "It's 15°C and cloudy in San Francisco."                      <- final text
```

That four-line exchange is the entire mechanism. Multi-agent systems,
subagents, and orchestration are all this same exchange, nested or chained.
Domain 1 below builds it from scratch, one script at a time.

## Setup

See `TOPIC1_README.md` for the full walkthrough (virtual environment, API
key, first call). Short version:

```
python -m venv .venv
source .venv/bin/activate        # or .venv\Scripts\Activate.ps1 on Windows
pip install anthropic requests
export ANTHROPIC_API_KEY="sk-ant-..."
python 00_setup_check.py
```

## How the scripts are organized

Each group below is a self-contained topic with its own README and its own
"one idea everything else builds on." Read the README before the scripts —
each is short and sets up why the scripts are sequenced the way they are.

| Scripts | Topic | Read first |
|---|---|---|
| `00`–`07` | Calling the API: the minimum shape of a request, streaming, errors, raw HTTP | `TOPIC1_README.md` |
| `08`–`12` | Agentic architecture: tool calls, the round trip, the agentic loop, session state, subagents | `DOMAIN1_README.md` |
| `13`–`17` | Tool design and MCP: naming, structured errors, running an MCP server and client | `DOMAIN2_README.md` |
| `18`–`21` | Reliable tool use at scale: strict schemas, tool search, task decomposition, parallel subagents | `DOMAIN1_2_LOOSE_ENDS_README.md` |
| `22`–`27` | Prompt engineering: role prompting, multishot, XML structure, JSON schema, self-correction, chain of thought | `DOMAIN3_README.md`, `DOMAIN3_FOLLOWUP_README.md` |
| `28` | Batch processing | `DOMAIN4_README.md` |
| `29`–`35` | Context management: context windows, token counting, prompt caching, compaction, context editing, stop reasons, refusals | `DOMAIN5_README.md` |

Run any script directly: `python <filename>`.

## A note on how these map to certification content

These scripts were built while working through the concepts covered by
Anthropic's Claude certification exams, and the groupings above follow that
exam's public domain structure. Nothing here is exam content — no exam
questions, no practice tests. It's the underlying mechanism, explained the
slow way, which happens to be organized the same way the exam blueprint is.

If you are preparing for the certifications themselves, see
[`certification-guide/`](certification-guide/README.md): where to start, how
hard each exam is, official links, and how I prepared.

## License

MIT. Use these however is useful to you.
