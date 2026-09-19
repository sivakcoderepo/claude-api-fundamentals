# Domain 3 follow-up: subagent files, hooks, and `/import`

The three items `DOMAIN3_README.md` flagged as extra surface. Same
`domain3_demo/` project, four new files added:

```
domain3_demo/
├── AGENTS.md                          # NEW -- stand-in for another agent's config
├── .claude/
│   ├── agents/
│   │   └── code-reviewer.md           # NEW -- a custom subagent definition
│   ├── hooks/
│   │   └── protect-files.sh           # NEW -- a hook's actual script
│   └── settings.json                  # NEW -- wires the hook to an event
```

Every frontmatter block and the JSON file were validated the same way as
before. The hook script got one more level of scrutiny this time — I
actually piped fake tool-call JSON through it and confirmed the exit
codes, rather than just checking the syntax parses:

```
echo '{"tool_input": {"file_path": "/repo/.env"}}' | protect-files.sh
Blocked: /repo/.env matches protected pattern '.env'
exit code: 2

echo '{"tool_input": {"file_path": "/repo/src/app.py"}}' | protect-files.sh
exit code: 0
```

That distinction — checking a script *parses* versus checking it *does
the right thing on real input* — is worth carrying into how you think
about hooks generally, since hooks are the one Domain 3 mechanism whose
entire job is behaving correctly under pressure, not just existing.

---

## Subagent files — `.claude/agents/*.md`

Don't confuse this with Domain 1's "subagent spawning." Back in
`12_subagent_spawn.py`, a subagent was a *pattern* — a tool whose handler
happened to run its own agentic loop, something you built by hand in
Python. `.claude/agents/*.md` is Claude Code's *own*, separate mechanism
for the same underlying idea: predefined, reusable subagent types that
Claude Code itself knows how to delegate to, no Python required.

```yaml
---
name: code-reviewer
description: Reviews code for quality and best practices. Use after writing or modifying a significant chunk of code, before committing.
tools: Read, Glob, Grep
model: sonnet
---

You are a code reviewer for this project. When invoked, analyze the code
that changed and give focused feedback...
```

Four fields worth knowing precisely:

- **`name`** — the identifier Claude uses to invoke this subagent, and
  what shows up in the `@`-mention typeahead.
- **`description`** — this is the *only* thing Claude reads to decide
  *when* to delegate to this subagent on its own. Vague description, unreliable
  delegation — same principle as tool descriptions from Domain 2's
  `13_confusing_tool_names.py`, just applied to subagents instead of
  tools.
- **`tools`** — restricts what this subagent can touch. `Read, Glob, Grep`
  here means this subagent can look at code and search, but can't edit
  anything or run shell commands — a reviewer that's structurally
  incapable of "fixing" what it's supposed to only be commenting on.
- **`model`** — which model answers when this subagent runs. You could
  put a cheaper/faster model on a narrow, well-defined subagent and save
  the expensive one for open-ended work.

Two variants worth knowing exist, without needing a file for each:

```yaml
disallowedTools: Write, Edit          # inherit everything EXCEPT these
```

```yaml
tools: Agent(worker, researcher), Read, Bash   # a "coordinator" subagent
                                                 # that can delegate to
                                                 # OTHER named subagents
```

That second one is the closest thing to true multi-agent orchestration
Claude Code offers natively — a subagent whose own tool list includes
other subagents by name, letting you build a small hierarchy without
writing any of the dispatch code `10_the_agentic_loop.py` had to write by
hand.

**Precedence, when names collide** (highest wins): managed (org-deployed)
→ built-in → project `.claude/agents/` → user `~/.claude/agents/` →
plugin. Same shape of "closer and more specific wins" as the `CLAUDE.md`
hierarchy, applied to a different artifact.

---

## Hooks — the mechanism CLAUDE.md itself tells you to reach for

Remember this line from the very first Domain 3 research pass: *"If the
instruction is something that must run at a specific point... write it as
a hook instead. Hooks execute as shell commands at fixed lifecycle events
and apply regardless of what Claude decides to do."* That's the entire
reason hooks exist as a separate mechanism from `CLAUDE.md`. A `CLAUDE.md`
instruction is a *request* Claude reads and tries to follow. A hook is
*enforced*, mechanically, every time, whether or not Claude "agrees."

Two pieces work together:

**The script** (`.claude/hooks/protect-files.sh`) does the actual check.
It reads JSON from stdin — the same shape every hook receives — pulls out
the field it cares about, and communicates its verdict entirely through
the **exit code**:

```bash
INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

for pattern in ".env" "package-lock.json" ".git/"; do
  if [[ "$FILE_PATH" == *"$pattern"* ]]; then
    echo "Blocked: $FILE_PATH matches protected pattern '$pattern'" >&2
    exit 2       # <-- 2 means "block this"
  fi
done

exit 0             # <-- 0 means "no objection"
```

**The wiring** (`.claude/settings.json`) tells Claude Code *when* to run
that script:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [{ "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/protect-files.sh" }]
      }
    ]
  }
}
```

`PreToolUse` is the event — fires *before* a tool call executes, and can
block it. `"matcher": "Edit|Write"` narrows it to only fire before the
`Edit` or `Write` tools — not `Bash`, not `Read`. Worth memorizing the
exit code contract, since it's simple and exact:

| Exit code | Meaning |
|---|---|
| `0` | No objection. Normal permission flow continues. |
| `2` | Block the action. `stderr` becomes Claude's feedback so it can adjust. |
| anything else | Depends on stdout — covered in the full reference, less common to need |

A short, non-exhaustive taste of *which* events exist, since there are
dozens: `SessionStart` (session begins), `UserPromptSubmit` (before your
message reaches Claude), `PreToolUse`/`PostToolUse` (around every tool
call), `Stop` (Claude finishes responding), `SubagentStart`/`SubagentStop`.
The pattern to internalize isn't the full list — it's that hooks exist at
*every* meaningful lifecycle moment, and the one you reach for depends on
whether you need to act *before* something (to possibly block it) or
*after* (to react to what already happened).

**Where a hook can live** — same layered idea as everything else in this
domain: `~/.claude/settings.json` (all your projects), `.claude/settings.json`
(one project, committable to git — what this demo uses), `.claude/settings.local.json`
(one project, gitignored), managed policy settings (org-wide), or even
inline in a skill's or subagent's own frontmatter, active only while that
skill/subagent is running.

---

## `/import` — pulling in another agent's configuration

No file to build for this one — it's a command you run once, live, inside
a Claude Code session. `AGENTS.md` in `domain3_demo/` is there so this
isn't purely abstract: imagine this repo already had that file because
someone previously used it with Cursor or GitHub Copilot.

Running `/import` in that project does two things, per the docs:

1. **Appends a one-time copy** of `AGENTS.md`'s content into the matching
   `CLAUDE.md` — so Claude Code starts respecting instructions that were
   written for a different tool, without you retyping them.
2. **Carries over MCP servers, commands, subagents, and skills** from
   whatever the other tool's config format defined, translating them into
   Claude Code's own conventions where applicable.

Distinguish this from what `/init` does, since they sound similar and are
easy to conflate: **`/init` generates a new `CLAUDE.md` by reading your
codebase** — it has no prior file to work from, it derives conventions
from the code itself. **`/import` reads an *existing* config file from a
*different* tool** and folds it in. You'd typically run `/init` on a fresh
project with no existing agent config, and `/import` on a project that
already has `AGENTS.md`, `.cursor/rules/`, or similar from prior tooling.

One more related fact worth keeping distinct: `/init` *itself* also reads
some of these other formats — Cursor rules, Copilot instructions — and
folds relevant parts into the `CLAUDE.md` it generates. So there's real
overlap between what `/init` and `/import` each do; the clean way to keep
them apart for the exam is **`/init` derives from your code, `/import`
copies from another tool's existing config file** — different *sources*,
occasionally overlapping *destinations*.

---

## Vocabulary check (exam terms mapped to files)

| Exam term | What it is here |
|---|---|
| "Subagent spawning" (Domain 1, API-level) | `12_subagent_spawn.py` — a tool whose handler runs another agentic loop |
| Subagent *definitions* (Domain 3, product-level) | `.claude/agents/code-reviewer.md` — a reusable type Claude Code delegates to natively |
| Enforcing a rule "regardless of what Claude decides" | `.claude/hooks/protect-files.sh` + the `PreToolUse` wiring in `settings.json` |
| Deterministic vs. LLM-judgment enforcement | Exit-code hooks (deterministic) vs. `type: "prompt"`/`type: "agent"` hooks (judgment-based, not built here) |
| Bringing in another tool's config | `/import`, demonstrated against `AGENTS.md` |

---

## Small experiments worth running (in a real Claude Code session)

- Ask Claude to edit `.env` in a project with `protect-files.sh` wired up,
  and watch the block happen along with the `Blocked: ...` message — then
  compare that to just writing "never edit `.env`" in `CLAUDE.md` and
  asking the same thing, to feel the difference between *enforced* and
  *requested*.
- Type `@code-reviewer` (or ask a general question that should trigger
  it) after making a change, and see whether the vague-vs-detailed
  `description` principle from Domain 2 holds here too — try weakening the
  description to just `"Reviews code"` and see if delegation gets less
  reliable.
- Run `/hooks` in a real session to see the browser view the docs
  describe — every configured hook, grouped by event, with a live count.
- If you have a project with an existing `AGENTS.md` or `.cursor/rules/`,
  run `/import` for real and diff the resulting `CLAUDE.md` before and
  after.

---

That's Domain 3's full surface — the five items from the first pass, plus
these three. Domain 4 (Prompt Engineering & Structured Output, 20%) is
still open whenever you want it.

---

Sources: [Subagents](https://docs.claude.com/en/docs/claude-code/sub-agents) · [Automate actions with hooks](https://docs.claude.com/en/docs/claude-code/hooks-guide) · [How Claude remembers your project — AGENTS.md](https://docs.claude.com/en/docs/claude-code/memory#agentsmd)
