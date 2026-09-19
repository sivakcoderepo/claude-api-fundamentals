# Domain 5: Context Management & Reliability (15% of the exam)

Seven scripts, continuing the numbering from Domains 1-4 (`08`-`28`). This
is the last domain -- between this and the four before it, the syllabus
is fully covered. Two threads run through it, matching the domain's own
name: keeping a conversation's context small and relevant as it grows
(context windows, caching, compaction, context editing, token counting),
and keeping your application correct when Claude's response isn't a
plain answer (stop reasons, refusals, fallback).

Setup is identical to everything before -- see `README.md`. Almost every
script here calls a **beta feature**, which is new for this domain: `32`,
`33`, and `35` all require a `betas=[...]` header and the
`client.beta.messages` namespace instead of `client.messages`. Read the
"betas everywhere" section below before you run them.

---

## The lessons

| File | The one new idea |
|---|---|
| `29_context_windows_and_awareness.py` | Everything -- system, messages, tool defs, thinking -- counts toward one shared window; current Sonnet models track their own remaining budget automatically. |
| `30_token_counting.py` | `count_tokens` estimates a request's size for free, before you send it -- and the tokenizer itself changed on 4.7+ models. |
| `31_prompt_caching.py` | `cache_control` reuses a prior prefix at 10% of input price -- but only if the breakpoint sits on content that's actually identical across calls. |
| `32_compaction.py` | Server-side summarization replaces old conversation history automatically once you cross a token threshold. |
| `33_context_editing.py` | Finer-grained than compaction: clear just old tool results, in place, keeping everything else untouched. |
| `34_stop_reasons.py` | Seven `stop_reason` values, seven different correct responses -- and none of them are errors. |
| `35_refusals_and_fallback.py` | A refusal is a 200, not an exception; `fallbacks="default"` retries it on another model in one round trip. |

I don't have your API key, so none of these seven were run against the
real API on my end -- unlike the syntax + structural checks I could do
for earlier domains' pure-logic pieces (like the batch matching in
script 28), every script here needs a live response to prove out (real
`usage` fields, a real `context_management` block, an actual cache hit).
I did syntax-check all seven and checked each request body field-by-field
against the docs quoted in this README, but you should treat all seven as
unverified until you run them yourself. `32`, `33`, and `35` are also
beta features specifically, so budget for the possibility of a 400 if the
beta isn't enabled for your organization yet, separate from any ordinary
bug.

---

## Betas everywhere -- read this before running `32`, `33`, `35`

Every domain before this one used the stable `client.messages` API. This
domain is different: compaction, context editing, and server-side
fallback are all still in beta, which means two things every one of
those three scripts does that earlier scripts didn't:

```python
response = client.beta.messages.create(   # <-- .beta., not client.messages
    betas=["compact-2026-01-12"],          # <-- exact beta string required
    ...
)
```

Get the beta string wrong (a stale date, a typo) and you get a 400, not
a graceful fallback to non-beta behavior. If a script in this domain
errors immediately, check the beta header string against what's in that
script's docstring before assuming your code is broken -- these strings
change as features move through beta, so a snapshot from an older
tutorial may already be stale.

---

## Context windows: what actually counts (29)

The core fact: system prompt, every message (including tool results,
images, documents), your tool *definitions*, and everything Claude
generates including thinking -- all of it shares one window, and the
`usage` field is the only place that's ever fully honest about the
total. Two specifics worth exact recall:

- **Context awareness is model-specific and automatic.** Claude Sonnet 5,
  Sonnet 4.6, Sonnet 4.5, and Haiku 4.5 get an injected
  `<budget:token_budget>` tag in the system prompt and a
  `<system_warning>` update after every tool call -- you never send these
  yourself. Opus 4.7+, Fable 5, and Mythos 5 do **not** get this; they
  use the separate (beta) task budgets feature instead.
- **Prompt caching doesn't shrink the window.** Cached tokens still
  occupy context space -- caching changes what you're billed for those
  tokens, never whether they count toward the limit.

The name for why any of this matters: **context rot**. More tokens in
context isn't automatically better -- accuracy and recall measurably
degrade as token count grows, which is the whole reason curating context
(caching, compaction, editing) is a domain unto itself rather than "just
use a bigger window."

---

## Token counting is free -- use it before you're wrong (30)

`count_tokens` mirrors the real request shape (system, messages, tools,
images, PDFs) and returns just a number, at no cost and on its own rate
limit separate from message creation. The exam-relevant gotcha: **Claude
4.7 and later models use a different tokenizer that produces roughly 30%
more tokens for identical text.** A token budget calculated against an
older model and reused against Fable 5 or Mythos 5 will be wrong by a
wide margin -- always recount against the model you're actually about to
call, not a cached number from a different model generation.

---

## Prompt caching: the one mistake that costs the most (31)

The mechanism: mark a breakpoint with `cache_control`, and the API caches
everything up to and including that block. A **read** costs 10% of base
input price; a **write** costs 125% (5-minute TTL) or 200% (1-hour TTL).

The single most common way to burn money on this feature, straight from
the docs: **putting the breakpoint on content that changes every
request** -- a timestamp, the incoming user message. Cache writes happen
*only* at the exact breakpoint position; the system does not scan
backward looking for "content that happens to be stable," it only finds
entries a *prior* request already wrote at that *same* position. A
moving breakpoint never accumulates a match, so every request pays the
write cost and never gets a read. The fix is always the same: **place
the breakpoint on the last block that stays identical across the
requests you want to share a cache** -- the end of a static prefix, not
the varying suffix after it.

Two supporting facts: the lookback window that finds a prior write is
capped at 20 blocks, and a prompt shorter than the model's minimum
cacheable length (1,024 tokens for Sonnet 5, 512 for Opus 5) is silently
*not* cached -- no error, both cache fields just read 0.

---

## Compaction vs. context editing: same goal, different granularity (32, 33)

Both exist to keep a long-running conversation inside its context window
without you writing summarization code by hand. They're not
alternatives to pick between at random -- they solve different shapes of
the same problem:

| | Compaction (`32`) | Context editing (`33`) |
|---|---|---|
| What it does | Summarizes everything before a threshold into one block | Clears specific old content (tool results, thinking) in place |
| Granularity | Coarse -- replaces the whole prior history | Fine -- targets just tool results or just thinking blocks |
| Docs' framing | "The primary strategy for most use cases" | "For specific scenarios needing more fine-grained control" |
| Beta string | `compact-2026-01-12` | `context-management-2025-06-27` |

A detail worth having exact for each: compaction's trigger has an
**enforced minimum of 50,000 tokens** -- you cannot make it fire more
eagerly than that. Context editing's `clear_tool_uses` strategy has no
such floor; you set the threshold yourself, and `clear_at_least` protects
you from clearing so little that the resulting cache invalidation costs
more than the clearing saved.

---

## Stop reasons and refusals: it's a 200, not a crash (34, 35)

The single idea underneath both scripts: **`stop_reason` values are
successful responses, not errors.** A refusal, a truncation, a paused
server-tool loop -- all HTTP 200, all with valid response bodies. Code
that only wraps API calls in try/except and assumes anything that didn't
raise is a clean final answer will walk right past a refusal or a
mid-tool-call pause and treat it as real output.

Two pairs the exam likes to test people's ability to tell apart:

- **`tool_use` vs. `pause_turn`** -- both involve the server doing
  something mid-turn, but you continue them oppositely. `tool_use` means
  *you* run something and send back `tool_result` blocks. `pause_turn`
  means the server's own iteration limit on tools like `web_search` was
  hit (default 10 iterations); you continue by sending `response.content`
  back **as-is**, no wrapping. A response waiting on a client tool is
  never `pause_turn` -- only ever `tool_use`.
- **`max_tokens` vs. `model_context_window_exceeded`** -- both truncate
  the output, but `max_tokens` means *your* ceiling was the limiting
  factor (raising it helps), while `model_context_window_exceeded` means
  the model's window itself was the limit (raising `max_tokens` would not
  have helped -- you'd already run out of room).

On refusals specifically: it's a normal 200 with `stop_reason:
"refusal"`, billed as free if it happens before any output. Retrying on
the *same* model usually just earns a second refusal -- fallback only
works pointed at a *different* model, which is exactly what
`fallbacks="default"` automates in one round trip.

---

## Small experiments worth running

- In `29`, lower `max_tokens` on the big-essay call until you can force
  `stop_reason: "max_tokens"` instead of `model_context_window_exceeded"`
  -- notice both truncate the text, but only one tells you raising
  `max_tokens` would help.
- In `31`, move the `cache_control` breakpoint from the system prompt
  onto the (changing) user message and rerun twice. Watch
  `cache_read_input_tokens` stay at 0 forever -- the mistake the README
  above calls out, reproduced on purpose.
- In `32`, lower the compaction `trigger` as far as it goes (50,000) and
  run a genuinely long back-and-forth conversation until you see a real
  `compaction` block appear in `response.content`.
- In `33`, compare `keep={"type": "tool_uses", "value": 1}` against
  `value: 5` on the same tool-heavy loop -- watch how much sooner
  `applied_edits` shows up with the more aggressive setting.
- In `34`, delete the `stop_reason` dispatch in `handle_response` and
  replace it with `response.content[0].text` unconditionally. Run it
  against the `tool_use` case and see exactly what breaks.
- In `35`, run the same request through `fallbacks=[{"model":
  "claude-opus-4-8"}]` (naming your own fallback) instead of
  `fallbacks="default"`, and compare the `model` field in the response.

---

## That's all five domains

Domain 1 (Agentic Architecture & Orchestration, 27%), Domain 2 (Tool
Design & MCP Integration, 18%), Domain 3 (Claude Code Configuration &
Workflows, 20%), Domain 4 (Prompt Engineering & Structured Output, 20%),
and now Domain 5 (Context Management & Reliability, 15%) -- the full
syllabus, each with runnable scripts and a README tying the mechanism to
the exact wording the exam tends to test. If you want, I can put together
a cross-domain practice question set next, or do a focused pass on
anything that still feels shaky before you sit the exam.

---

Sources: [Context windows](https://platform.claude.com/docs/en/build-with-claude/context-windows) · [Compaction](https://platform.claude.com/docs/en/build-with-claude/compaction) · [Context editing](https://platform.claude.com/docs/en/build-with-claude/context-editing) · [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) · [Token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting) · [Stop reasons and fallback](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons) · [Refusals and fallback](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback)
