# Topic 1: Calling the Claude API — Send a Message, Get a Reply

Seven runnable scripts, smallest first. Run them in order. Each one adds exactly one idea.

---

## Setup (do this once)

**1. Get an API key**

Sign in at [platform.claude.com](https://platform.claude.com), go to Settings → API keys, create one. It starts with `sk-ant-`. Copy it now — you can't view it again later.

**2. Make a folder and a virtual environment**

A virtual environment is a private sandbox for this project's packages, so you don't pollute your system Python.

```
mkdir claude-lessons
cd claude-lessons
python -m venv .venv
```

Activate it:

| Shell | Command |
|---|---|
| PowerShell | `.\.venv\Scripts\Activate.ps1` |
| CMD | `.\.venv\Scripts\activate.bat` |
| macOS / Linux | `source .venv/bin/activate` |

You'll know it worked because your prompt now starts with `(.venv)`.

**3. Install the SDK**

```
pip install anthropic requests
```

**4. Set your key as an environment variable**

| Shell | Command |
|---|---|
| PowerShell | `$env:ANTHROPIC_API_KEY = "sk-ant-..."` |
| CMD | `set ANTHROPIC_API_KEY=sk-ant-...` |
| macOS / Linux | `export ANTHROPIC_API_KEY="sk-ant-..."` |

This lasts only for the current terminal window. Open a new one and you have to set it again. That's a feature, not a bug — your key never ends up in a file.

**5. Verify**

```
python 00_setup_check.py
```

Two `[OK]` lines means you're ready.

---

## The lessons

| File | The one new idea |
|---|---|
| `00_setup_check.py` | Confirm the SDK and key are in place. Calls nothing. |
| `01_hello_claude.py` | The minimum viable API call. |
| `02_unpack_response.py` | What the response object actually contains — blocks, `stop_reason`, token usage. |
| `03_system_prompt.py` | `system=` shapes the persona. It is *not* a message. |
| `04_multi_turn_chat.py` | The API has no memory. Your list is the memory. |
| `05_streaming.py` | Print the reply as it arrives instead of waiting. |
| `06_error_handling.py` | Which exception means what. |
| `07_no_sdk_raw_http.py` | The same call as one plain HTTPS POST. Removes the magic. |

Run each with `python <filename>`.

---

## The shape of every call

Strip away everything optional and this is what's left:

```python
import anthropic

client = anthropic.Anthropic()

message = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=200,
    messages=[{"role": "user", "content": "Hello!"}],
)

print(message.content[0].text)
```

Three required parameters, always:

- **`model`** — which Claude answers you
- **`max_tokens`** — hard ceiling on reply length. Not a target, a limit.
- **`messages`** — the conversation, as a list of `{"role": ..., "content": ...}` dicts

Everything else (`system`, `temperature`, `tools`, `stop_sequences`) is optional.

---

## Current model IDs

| Model | API ID | Price (in / out per Mtok) | Good for |
|---|---|---|---|
| Claude Fable 5 | `claude-fable-5` | $10 / $50 | Long-running agents, highest capability |
| Claude Opus 5 | `claude-opus-5` | $5 / $25 | Complex agentic coding, enterprise work |
| Claude Sonnet 5 | `claude-sonnet-5` | $2 / $10 | Best speed/intelligence balance — **use this while learning** |
| Claude Haiku 4.5 | `claude-haiku-4-5` | $1 / $5 | Fastest, cheapest |

These examples use Sonnet 5. Every model ID is a pinned snapshot — it won't silently change under you.

---

Two notes on model IDs:

- **Don't use `-latest` aliases.** Pin the exact ID so your code can't shift under you.
- **Old 3.x models are gone.** `claude-3-5-haiku-20241022` and `claude-3-7-sonnet` retired in Feb 2026; `claude-sonnet-4` and `claude-opus-4` in June 2026. Requests to retired models fail with `NotFoundError`. Check the [deprecations page](https://platform.claude.com/docs/en/about-claude/model-deprecations) if a model ID from a tutorial doesn't work.

---

## Deprecated: `temperature`, `top_p`, `top_k`

Older tutorials will tell you to tune `temperature`. Don't — on **Claude Opus 4.7 and later** (which includes Sonnet 5, Opus 5, and Fable 5), passing a non-default value returns a **400 error**.

```python
# WRONG on current models -- 400 BadRequestError
client.messages.create(model="claude-sonnet-5", temperature=0.2, ...)

# RIGHT -- steer with words instead
client.messages.create(
    model="claude-sonnet-5",
    system="Answer deterministically and concisely. No speculation.",
    ...
)
```

The parameters still exist in the SDK's type definitions so old code type-checks, but the behavior changed. Prompting replaced them.

---

## Six things that bite beginners

**0. `anthropic.Anthropic` is not `anthropic.Anthropic()`.**

```python
client = anthropic.Anthropic     # WRONG -- that's the class itself
client = anthropic.Anthropic()   # RIGHT -- an instance
```

Forget the parentheses and you get the baffling `AttributeError: 'cached_property' object has no attribute 'create'`. The SDK defines `messages` as a `cached_property`, and descriptors only evaluate when accessed through an instance — reach for it on the class and you get the raw descriptor back. If a name is `CapitalizedLikeThis`, it's a class, and you need `()`.



**1. `message.content` is a list, not a string.**

```python
print(message.content)          # [TextBlock(text='Hi!', type='text')]  -- ugly
print(message.content[0].text)  # Hi!                                   -- right
```

The robust version, which survives responses containing tool-use or thinking blocks:

```python
text = "".join(b.text for b in message.content if b.type == "text")
```

**2. There is no `"system"` role.**

```python
messages=[{"role": "system", "content": "..."}]   # WRONG — will error
system="...", messages=[...]                       # RIGHT — top-level param
```

Only `"user"` and `"assistant"` are valid roles. If you've used other providers, this is the habit to unlearn.

**3. `max_tokens` is a cliff, not a suggestion.**

Set it too low and the reply stops mid-word. Check `message.stop_reason` — if it says `"max_tokens"`, you truncated it. `"end_turn"` means Claude finished naturally.

**4. Memory is your job.**

Every call is stateless. Appending the assistant's reply back into your `messages` list is what creates continuity. Skip it and Claude forgets everything.

**5. Never hardcode your key.**

`anthropic.Anthropic()` with empty parentheses reads `ANTHROPIC_API_KEY` from the environment. Use that. Keys pasted into source files get committed, screenshotted, and leaked.

---

## Small experiments worth running

Change one thing at a time and watch what happens:

- Set `max_tokens=10` in `01_hello_claude.py`. Look at `stop_reason` in script 02.
- Swap `model="claude-sonnet-5"` for `model="claude-haiku-4-5"` and compare speed, token counts, and answer style.
- In script 04, comment out the final `conversation.append(...)` and try to have a two-turn conversation. Watch the amnesia.
- In script 04, note how `input_tokens` grows every turn. That's the whole transcript being re-billed each round — the exact problem prompt caching solves.
- In script 05, delete `flush=True`. The streaming effect disappears entirely.

---

## Where this goes next

Natural follow-on topics, roughly in order of how they build on each other:

1. `temperature`, `top_p`, and `stop_sequences` — controlling the output
2. Tool use / function calling — the `tool_use` stop reason and the loop it implies
3. Structured outputs — getting reliable JSON back
4. Vision — sending images as content blocks
5. Prompt caching — cutting cost on repeated long prefixes
6. Token counting before you send
7. The Batch API — 50% off for non-urgent work
8. Async with `AsyncAnthropic` and `asyncio`

Say the word and I'll build the next set the same way.

---

Sources: [Get started](https://platform.claude.com/docs/en/get-started) · [Messages API reference](https://platform.claude.com/docs/en/api/messages) · [Models overview](https://platform.claude.com/docs/en/about-claude/models/overview)
