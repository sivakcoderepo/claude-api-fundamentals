# Domain 3: Claude Code Configuration & Workflows (20% of the exam)

Different shape of lesson than Domains 1 and 2. There's no Messages API
here — this domain is entirely about *files and CLI flags* that shape how
Claude Code behaves. So instead of runnable Python scripts, this is a real
miniature project (`domain3_demo/`) containing the actual configuration
files, plus this README connecting each one to the exam vocabulary.

Every YAML frontmatter block below was validated with PyYAML before being
written — same discipline as testing the MCP scripts in earlier domains,
just applied to config files instead of code.

```
domain3_demo/
├── CLAUDE.md                          # project-level instructions
├── CLAUDE.local.md                    # personal, gitignored instructions
├── .claude/
│   ├── rules/
│   │   ├── testing.md                 # unconditional rule
│   │   └── api-style.md               # path-scoped rule (paths: frontmatter)
│   └── skills/
│       ├── summarize-changes/SKILL.md # "knowledge" skill -- auto-invoked
│       └── deploy/SKILL.md            # "task" skill -- context: fork
└── .github/
    └── workflows/
        ├── claude.yml                 # interactive mode: responds to @claude
        └── daily-report.yml           # automation mode: scheduled cron run
```

---

## The `CLAUDE.md` hierarchy

Four scopes, loaded in this order — broadest to narrowest, so more
specific instructions get read *after* general ones:

| Scope | Location | Shared with |
|---|---|---|
| Managed policy | `/etc/claude-code/CLAUDE.md` (Linux), platform-specific elsewhere | Everyone on the org, can't be excluded |
| User | `~/.claude/CLAUDE.md` | Just you, every project |
| Project | `./CLAUDE.md` or `./.claude/CLAUDE.md` | Your team, via git |
| Local | `./CLAUDE.local.md` | Just you, this project only — gitignore it |

`domain3_demo/CLAUDE.md` and `domain3_demo/CLAUDE.local.md` are the
project and local layers, side by side, so you can see the actual
difference in what belongs in each: build commands and team conventions
in `CLAUDE.md`; a personal dev-server port and local test credentials in
`CLAUDE.local.md`.

Three rules worth knowing precisely, since they're easy to get backwards:

- **All discovered files get concatenated, not overridden.** A user
  `CLAUDE.md` and a project `CLAUDE.md` both load, in full, every session.
- **Order matters**: root-of-tree files load before files closer to your
  working directory, and within one directory, `CLAUDE.local.md` loads
  right after `CLAUDE.md` — your personal notes are the last thing read
  at that level.
- **Size discipline is explicit in the docs**: target under 200 lines per
  file. `domain3_demo/CLAUDE.md` has a maintainer-only HTML comment
  reminding future-you of exactly this — and that comment gets stripped
  before Claude ever sees it, so it costs zero context tokens.

Run `/init` in a real project to have Claude generate a starting
`CLAUDE.md` from the actual codebase, rather than writing one from
scratch.

---

## `.claude/rules/` — the same instructions, split and scoped

Two files in `domain3_demo/.claude/rules/`, deliberately different:

**`testing.md`** has no frontmatter at all. It loads every session,
unconditionally, at the same priority as `.claude/CLAUDE.md` — it's really
just an organizational split, not a different loading behavior.

**`api-style.md`** has this at the top:

```yaml
---
paths:
  - "src/api/**/*.ts"
  - "src/api/**/*.tsx"
---
```

This is the mechanism the exam guide names specifically — **path-scoped
rules**. This content only enters Claude's context when Claude reads a
file matching one of those globs. Work anywhere outside `src/api/`, and
this rule never loads at all — you pay zero context cost for instructions
that don't apply to what you're doing right now. That's the entire reason
this exists as a separate mechanism from just writing more into
`CLAUDE.md`: `CLAUDE.md` content loads *every* session regardless of
relevance; rules can be conditional.

Glob patterns worth memorizing the shape of:

| Pattern | Matches |
|---|---|
| `**/*.ts` | All TypeScript files, any directory |
| `src/**/*` | Everything under `src/` |
| `src/**/*.{ts,tsx}` | Brace expansion — both extensions in one pattern |

---

## Skills — the difference between the two files, and why it matters

Two skills, two different jobs, on purpose:

**`summarize-changes/SKILL.md`** — pure "knowledge" content:

```yaml
---
name: summarize-changes
description: Summarize the current git diff in plain English, grouped by area of the codebase
---
```

Minimal frontmatter. Claude can invoke this itself when relevant to the
conversation, or you can type `/summarize-changes`. This is actually the
docs' own quickstart example, copied faithfully — worth knowing it's the
canonical "simplest possible skill" shape.

**`deploy/SKILL.md`** — a "task" with real consequences:

```yaml
---
name: deploy
description: Deploy the application to production
context: fork
disable-model-invocation: true
allowed-tools: Bash(npm run build) Bash(npm run deploy)
---
```

Three fields doing real work here, and this is the exact vocabulary the
exam guide names for Domain 3:

- **`context: fork`** — runs the skill's instructions as the prompt for a
  brand-new subagent, in complete isolation from your current
  conversation history. The skill body itself becomes what drives that
  subagent — not a message *to* Claude, but Claude's *entire task*.
- **`disable-model-invocation: true`** — Claude can never trigger this
  skill on its own, no matter how much the conversation looks like it's
  heading toward a deploy. Only a human typing `/deploy` can start it.
  This is the deliberate safety valve for anything with side effects —
  you don't want Claude deciding to deploy because the code "looks ready."
- **`allowed-tools: Bash(npm run build) Bash(npm run deploy)`** — pre-
  approves exactly these two shell commands for the duration of this
  skill's invocation, so it doesn't stop to ask permission mid-task. The
  grant is scoped precisely to those commands, not "all of Bash."

The docs make an important warning explicit, worth repeating: `context:
fork` only makes sense for a skill with an actual task in its body. A
skill that's just guidelines ("use these API conventions") would hand a
forked subagent guidelines with nothing to *do*, and it returns with
nothing meaningful.

---

## Plan mode — no file needed, just a CLI flag and a keybinding

Plan mode isn't configuration you write once; it's a *session state* you
toggle. Two ways in:

```
claude --permission-mode plan
```

or mid-session, press `Shift+Tab` repeatedly until the status bar shows
`⏸ plan mode on`.

The mechanism: Claude reads files, searches the codebase, and proposes a
plan — but makes **zero edits** until you explicitly approve. This is the
"direct execution" comparison the exam names: normal Claude Code sessions
can read *and* write as they go; plan mode splits that into a read-only
exploration phase followed by an explicit approval gate before any file
gets touched.

Compare this to `20_task_decomposition.py` from Domain 1 — same shape of
idea, different layer. That script forced an explicit, inspectable
planning step in *API code*, using `tool_choice` to make a `create_plan`
tool call mandatory before any subagent ran. Plan mode is the identical
idea built into Claude Code itself, at the product level, with the
approval step being a human in a terminal instead of an `if` statement in
Python.

Reach for it — per the docs' own rule of thumb — when you can't yet name
the specific files and invariants a change will touch. If you already
know exactly what needs to happen, plan mode is overhead; if the blast
radius of a change is unclear, it's a cheap way to catch a bad approach
before any code is written.

---

## CI/CD integration — two workflow files, two different modes

`domain3_demo/.github/workflows/` has both, matching the exam guide's "CI/CD
integration patterns" line item directly.

**`claude.yml`** — **interactive mode**. No `prompt` input, so Claude sits
idle until someone writes `@claude` in a PR or issue comment, then
responds to that specific request:

```yaml
on:
  issue_comment:
    types: [created]
jobs:
  claude:
    if: contains(github.event.comment.body, '@claude')
    steps:
      - uses: actions/checkout@v6
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
```

**`daily-report.yml`** — **automation mode**. A `prompt` input is present,
so this runs unattended, no mention required, triggered by a cron
schedule instead of a human:

```yaml
on:
  schedule:
    - cron: "0 9 * * *"
jobs:
  report:
    steps:
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: "Generate a summary of yesterday's commits and open issues"
          claude_args: |
            --model claude-sonnet-5
            --allowedTools "mcp__github__list_commits,mcp__github__list_issues"
```

The rule the docs state directly: **the action detects which mode to run
in based purely on whether you gave it a `prompt` input.** No `prompt` →
waits for `@claude`. A `prompt` → runs immediately on whatever GitHub
event triggered the workflow.

A genuinely fun, real gotcha, caught while validating these files: parse
either workflow with a generic YAML library and the top-level key `on:`
comes back as the Python **boolean `True`**, not the string `"on"`. This
isn't a bug in the file — it's real YAML 1.1 behavior, where bare
`on`/`off`/`yes`/`no` are recognized as booleans. GitHub's own workflow
parser special-cases this so `on:` behaves correctly for Actions, but a
plain `yaml.safe_load()` doesn't know that convention, so it happily
hands you `{True: {...}}`. Worth remembering the next time a YAML file
does something inexplicable — check whether a bare word got silently
type-coerced, the same category of surprise as Pydantic converting
`"20.50"` into a real `float` for you.

Beyond these two files, `claude_args` is where CLI flags travel through
CI, same flags as running Claude Code locally: `--max-turns 5` to cap
iterations, `--model` to pin a model, `--mcp-config` to wire in MCP
servers, `--allowedTools` to grant specific tools without a prompt.
Setting `--max-turns` and a workflow-level timeout together is the
standard way to keep a misbehaving automated run from burning through
your GitHub Actions minutes or API budget unattended.

---

## Vocabulary check (exam terms mapped to files)

| Exam term | What it is in `domain3_demo/` |
|---|---|
| "CLAUDE.md hierarchy (user, project, directory)" | `CLAUDE.md` + `CLAUDE.local.md`, plus the four-scope table above |
| "`.claude/rules/` with YAML frontmatter for path-scoping" | `.claude/rules/api-style.md`'s `paths:` field |
| "Custom skills with `context: fork`" | `.claude/skills/deploy/SKILL.md` |
| "`allowed-tools`" | Same file — `Bash(npm run build) Bash(npm run deploy)` |
| "Plan mode vs. direct execution" | `claude --permission-mode plan`, no file — a CLI/session toggle |
| "CI/CD integration patterns" | Both files under `.github/workflows/` — interactive vs. automation mode |

---

## Small experiments worth running (in a real Claude Code session, not this one)

- Run `/context` in any session and look under **Memory files** to see
  exactly which `CLAUDE.md`/`CLAUDE.local.md`/rule files actually loaded
  — the docs specifically recommend this as the first debugging step when
  Claude doesn't seem to be following an instruction.
- Create a file at `src/api/users.ts` in a real project with `api-style.md`
  installed, and ask Claude to read it — then check `/context` again and
  confirm the rule appears only now, not before.
- Type `/deploy` in a session with `deploy/SKILL.md` installed and watch
  it run as an isolated subagent; then try asking Claude in plain
  conversation to "deploy this to production" and confirm it *doesn't*
  self-trigger, because of `disable-model-invocation: true`.
- Toggle plan mode with `Shift+Tab` mid-session, ask for a moderately
  large change, and read the plan it proposes before approving anything —
  compare the experience to a normal session where edits just happen.

---

## Where this goes next

Domain 3 has more surface than these five items alone — subagent
definitions with their own `agents/*.md` files, hooks that run shell
commands at fixed lifecycle events (the docs' recommended fix when
CLAUDE.md instructions aren't reliable enough), and the `/import` command
for pulling in other coding agents' config. Worth a follow-up pass if you
want full depth here.

Otherwise, Domain 4 (Prompt Engineering & Structured Output, 20%) is the
next one by weight — few-shot prompting, `tool_use` with JSON schemas
(you've already touched this in `18_strict_tool_use.py`), validation-retry
loops, the Message Batches API, and multi-pass review architectures. Say
the word.

---

Sources: [How Claude remembers your project](https://docs.claude.com/en/docs/claude-code/memory) · [Agent Skills](https://docs.claude.com/en/docs/claude-code/skills) · [Common workflows — Plan before editing](https://docs.claude.com/en/docs/claude-code/common-workflows#plan-before-editing) · [Claude Code GitHub Actions](https://docs.claude.com/en/docs/claude-code/github-actions)
