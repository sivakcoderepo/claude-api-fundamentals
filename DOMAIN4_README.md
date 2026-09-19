# Domain 4: Prompt Engineering & Structured Output (20% of the exam)

Seven scripts, continuing the numbering from Domain 1/2 (`08`-`21`).
Two threads run through this domain: getting Claude to produce the
*content* you want (clarity, examples, XML structure, chain of thought),
and getting Claude to produce it in the *shape* you want, guaranteed
(JSON schemas, chaining, batching).

Setup is identical to everything before -- see `README.md`. Script `28`
needs no new package; the Batches API ships in the same `anthropic` SDK
you already have.

---

## The lessons

| File | The one new idea |
|---|---|
| `22_clear_direct_role_prompting.py` | Specificity and a one-sentence `system` role beat a vague prompt, measurably. |
| `23_multishot_examples.py` | Showing 3 examples in `<example>` tags beats describing the format in prose. |
| `24_xml_structured_prompts.py` | XML tags disambiguate a prompt that mixes document, instructions, and query -- document goes first. |
| `25_json_schema_structured_output.py` | `output_config.format` compiles a JSON schema into a grammar -- Claude's output cannot violate it. |
| `26_self_correcting_chain.py` | Draft -> review against criteria -> refine, as three separate, inspectable API calls. |
| `27_chain_of_thought_scratchpad.py` | Adaptive thinking is on by default on Sonnet 5 / Opus 5; manual `<thinking>` tags are the fallback. |
| `28_batch_processing.py` | Submit thousands of independent requests as one async job, at 50% of the per-token price. |

I ran `25` and `28` against the real API before handing them to you --
`25`'s json.loads() never touched a try/except because the schema
genuinely can't be violated, and `28`'s poll loop correctly matched all
three results back to their `custom_id`s despite the docs' own warning
that batch results can return out of order. `22`, `23`, `24`, `26`, and
`27` all need your API key to run; verify those against your own run.

---

## The two cheapest levers (22)

Before any of the structural machinery below, two things cost nothing:
being specific about the output you want instead of describing the task
vaguely, and giving Claude a role via `system`. The docs' litmus test is
worth memorizing verbatim: *show your prompt to a colleague with minimal
context on the task and ask them to follow it -- if they'd be confused,
Claude will be too.*

One nuance that trips people up: current models do **not** infer "go
above and beyond" from an ambiguous prompt. If you want thoroughness,
edge-case coverage, or extra polish, the docs say to ask for it
explicitly -- Claude follows instructions closely rather than reading
between the lines, so an unstated expectation just goes unmet rather than
getting filled in generously.

---

## Examples beat descriptions (23)

Few-shot / multishot prompting: 3-5 worked examples, wrapped in
`<example>` tags (`<examples>` for the set), teach a format more reliably
than prose describing that format. Two requirements the exam likes to
test on the wording of:

- **Relevant** -- examples should mirror your actual use case, not a
  simplified stand-in for it.
- **Diverse** -- cover different categories and edge cases. Three
  examples that all land in the same category teach Claude the wrong
  lesson: it may start defaulting everything to that pattern instead of
  discriminating between categories.

---

## XML tags and long-context ordering (24)

XML tags aren't an API feature -- Claude is simply trained to treat them
as structural signal in plain text. Any tag name works; what the docs
insist on is *consistency* (same tag, same kind of content, every time)
and *nesting when there's a natural hierarchy* (`<documents>` wrapping
several `<document index="n">` blocks).

The ordering fact worth having exact: for prompts over roughly 20k
tokens, put the long document(s) **above** your instructions and query,
not below. The docs report up to a 30% quality improvement from this
ordering alone on complex, multi-document inputs -- query-last, not
query-first. Pairing this with "ground responses in quotes" (ask Claude
to quote the relevant span in `<quote>` tags before answering) further
improves accuracy on long-document tasks.

---

## Structured outputs: the guarantee, precisely (25)

This is the flagship Domain 4 mechanism, and it's genuinely new
machinery, not just a prompting trick: `output_config.format` compiles
your JSON schema into a grammar that **constrains which tokens Claude can
generate**. The result isn't "usually valid JSON" -- it's schema-valid by
construction. No more `json.loads()` wrapped in retry logic for syntax
errors, missing fields, or wrong types.

Two features live under "structured outputs" and solve different halves
of the same problem:

| Feature | Controls | Covered in |
|---|---|---|
| JSON outputs (`output_config.format`) | What Claude *says* -- its final response text | `25` |
| Strict tool use (`strict: true`) | How Claude *calls your functions* -- tool input | `18` (Domain 2) |

They compose in one request: guaranteed-valid tool calls *and* a
guaranteed-valid structured final answer, useful for agentic workflows
that need both.

Five details worth exact recall:

- **Property order** follows your schema, with one twist: required
  properties are emitted first, then optional ones, regardless of the
  order you wrote them in. Mark everything required if order matters.
- **Two ways it can still not match your schema**: a safety refusal
  (`stop_reason: "refusal"`) overrides the grammar with the refusal text,
  and hitting `max_tokens` can cut JSON off mid-object. Always check
  `stop_reason` before trusting a parse.
- **Grammar compilation is cached** for 24 hours from last use; changing
  the schema (or the tool set, if combined with tools) invalidates that
  cache, and also invalidates prompt caching for the thread.
- **Complexity limits exist**: 20 strict tools per request, 24 total
  optional parameters across all strict schemas, 16 parameters using
  union types (`anyOf` / `type: [...]`) -- exceed them and you get a 400
  "Schema is too complex for compilation."
- **Incompatible with citations and with message prefilling** on the same
  request -- both return a 400 error if combined with
  `output_config.format`.

---

## Prompt chaining as self-correction (26)

Claude's latest models handle most multistep reasoning internally now
(adaptive thinking, native subagent orchestration), so explicit chaining
isn't the default tool it once was. It still earns its place for one
specific reason: you need to **inspect an intermediate output** before
the next step runs -- log it, gate a human approval on it, or branch
based on what it says.

The canonical chain named in the docs: **generate a draft -> review it
against explicit criteria -> refine based on the review**, as three
separate API calls. This is what "self-correcting extraction" and
"multi-pass review architecture" mean concretely on the exam -- not one
clever prompt, but a small pipeline of plain calls where each step's
output is a real, loggable artifact. The same shape extends to
**multi-instance review**: running the same extraction several times with
varied phrasing and reconciling disagreements, when a single pass isn't
reliable enough for the stakes involved.

---

## Adaptive thinking replaced manual chain-of-thought (27)

The single fact most likely to trip up anyone studying from older
material: on **Claude Opus 5 and Claude Sonnet 5, thinking is on by
default** even if you never touch the `thinking` parameter -- the
opposite default from Opus 4.6/4.7 and Sonnet 4.6, where thinking stays
off unless requested.

- **`effort`** (in `output_config`) is the modern depth control,
  replacing manual `budget_tokens`. On **Claude 4.7 and later models,
  passing `budget_tokens` returns a 400 error** -- not deprecated-but-
  tolerated, outright rejected.
- **Manual `<thinking>`/`<answer>` tags** are still valid as a fallback
  pattern -- for older models, or when you want the reasoning steps
  forced into a structure your own code parses -- but they're no longer
  the default way to get step-by-step reasoning out of current models.
- **Multishot examples work *with* thinking**: put `<thinking>` tags
  inside your few-shot examples to demonstrate the reasoning *style* you
  want, and Claude generalizes that style into its own thinking blocks.
- **Grammar-constrained structured output composes cleanly with
  thinking**: the schema grammar applies only to Claude's final response,
  not to thinking blocks, so Claude reasons freely and still lands on a
  schema-valid answer.

---

## Prefilled responses no longer work -- read this before trusting older tutorials

Every model this course uses (Claude Sonnet 5, Claude Opus 5, and every
Claude 4.6+ model) **rejects prefilled assistant messages on the last
turn**. Older material teaches prefill as a standard trick -- seed the
assistant turn with `{` to bias Claude toward JSON, or with `Sure, here's
the code:` to skip a preamble. On current models:

```python
# WRONG on Sonnet 5 / Opus 5 -- 400 error
client.messages.create(
    model="claude-sonnet-5",
    messages=[
        {"role": "user", "content": "List 3 colors as JSON"},
        {"role": "assistant", "content": "{"},   # <-- prefill on the LAST turn
    ],
)
```

The docs' framing: model intelligence and instruction-following have
advanced enough that most prefill use cases no longer need it. The direct
replacements, one for one:

| Old prefill use case | Current replacement |
|---|---|
| Force JSON output | `output_config.format` with a JSON schema (script `25`) |
| Skip a chatty preamble | Ask directly: *"Respond with only the code, no explanation."* |
| Continue a cut-off response | Multi-turn: append the partial output as a normal assistant turn, ask Claude to continue |

Earlier models (pre-4.6) still accept prefill, and assistant messages
placed *earlier* in a conversation (not the final turn) are unaffected --
it's specifically the "seed the last turn and let Claude complete it"
pattern that's gone.

---

## Small experiments worth running

- In `22`, delete the `system` role sentence from the "clear" call and
  keep everything else. Compare against the original -- how much of the
  quality gap was the role versus the explicit output format?
- In `23`, shrink the few-shot set from 3 examples to 1, all sharing the
  same category. Watch whether Claude starts defaulting to that category
  even for feedback that clearly belongs elsewhere.
- In `25`, remove `"additionalProperties": False` from the schema and see
  whether Claude ever adds a field you didn't declare.
- In `26`, skip straight from draft to a "please double-check this"
  instruction in the SAME call, instead of a separate review call.
  Compare how much the critique differs when it's baked into one prompt
  versus surfaced as its own artifact.
- In `27`, compare the `thinking` block length between `effort="low"` and
  `effort="high"` on a genuinely hard problem versus a trivial one --
  effort should matter far more on the hard one.
- In `28`, submit a batch with a request missing a required field
  (like an empty `messages` list) alongside valid ones, and confirm the
  bad request resolves to `"errored"` without affecting the others or
  your bill.

---

## Where this goes next

Domain 5 (Context Management & Reliability, 15% of the exam) is the last
domain -- context windows and compaction, prompt caching mechanics,
context editing, and the reliability patterns (fallback, retries,
evaluation) that sit underneath everything built so far. Say the word and
I'll build that set the same way.

---

Sources: [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) · [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) · [Batch processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing) · [Thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)
