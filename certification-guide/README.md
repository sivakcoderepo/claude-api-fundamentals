# Claude Certifications: What Worked for Me

A practical guide to Anthropic's Claude certification track: what each exam
covers, how hard each one is, where to start, which resources to use, and how
to prepare. It was written for a team session after I passed all five
certifications in 2026.

This is practitioner advice, not official guidance. Exam content is
confidential, so this covers domains and approach, not questions. When
anything here disagrees with the official exam guide, the guide wins.

## Contents

- [The track](#the-track)
- [Exam mechanics](#exam-mechanics)
- [Difficulty](#difficulty)
- [Where to start](#where-to-start)
- [Resources](#resources)
- [My strategy](#my-strategy)
- [My timeline](#my-timeline)
- [Recommended prep](#recommended-prep)
- [Exam-day tactics](#exam-day-tactics)
- [The one thing to remember](#the-one-thing-to-remember)

## The track

Five certifications, three role paths.

| Certification | Code | Built for | Fee (USD) | My score |
|---|---|---|---|---|
| Associate – Foundations | CCAO-F | Anyone using Claude at work: BAs, PMs, consultants | $99 | 950 |
| Developer – Foundations | CCDV-F | Engineers building on the API, SDK, Claude Code, MCP | $125 | 985 |
| Developer – Professional | CCDV-P | Engineers running Claude systems in production | $175 | 911 |
| Architect – Foundations | CCAR-F | Solution architects designing agent systems | $125 | 880 |
| Architect – Professional | CCAR-P | Enterprise architects: integration, governance, evaluation | $175 | 882 |

Fees are list price before partner-tier discounts. Scores are scaled out of
1,000.

The three ladders: Associate is standalone; Developer goes Foundations to
Professional; Architect goes Foundations to Professional. The Professional
exams have no formal prerequisite, but they assume Foundations-level
knowledge.

## Exam mechanics

The format is the same across every exam:

- **120 minutes** of testing time, about 135 minutes in the seat.
- **Passing score: 720** on a 100–1,000 scale.
- **Closed book:** no Claude, no docs, no translation tools. Proctored online
  through Pearson OnVUE or at a Pearson test center.
- **Valid for 12 months.** On-time renewal is a free, unproctored check.
- **Question style:** multiple choice and multiple response, mostly long
  scenarios where every option sounds reasonable. You pick the one that fits
  the constraints.
- **Eligibility:** register with your company email; exams are open to Claude
  Partner Network organizations.
- **Retakes:** a failed attempt means a 14-day wait and a full-fee retake, so
  book with some buffer.

These are not recall exams. Scenario questions test judgement — which design,
which fix, which trade-off — and that should shape how you prepare.

## Difficulty

How hard each one felt to me, easiest first. This is my own read of effort and
depth, not an official rating.

| Rank | Certification | Level | My score |
|---|---|---|---|
| 1 | Associate – Foundations | Entry: concepts and usage | 950 |
| 2 | Developer – Foundations | Moderate: needs hands-on API work | 985 |
| 3 | Architect – Professional | Moderate-hard: governance and evaluation | 882 |
| 4 | Architect – Foundations | Hard: broad design trade-offs | 880 |
| 5 | Developer – Professional | Hardest: production operations | 911 |

Scores don't map neatly to difficulty. Architect – Professional came four days
after Architect – Foundations, so the overlap helped a lot.

## Where to start

**My pick: Architect – Foundations first.** It covers the base every other
exam builds on: agent design, tools, MCP, context and reliability. Once you
have it, the others are mostly deeper cuts of the same domains.

- **Easier first win: Developer – Foundations.** Lower difficulty if you
  already code against an API, and a good confidence builder before Architect.
- **Non-coding roles: Associate.** For BAs, PMs, testers and delivery leads.
  It builds the vocabulary for everything else.

Then climb: Architect – Professional while Foundations is fresh, and
Developer – Professional once you've run Claude in production.

## Resources

In the order I'd use them:

1. **Official exam guides.** Read first: they are the domain map and the
   authority on scope.
2. **Partner Academy prep paths.** One learning path per certification, free.
   Build fluency before any practice tests.
3. **Hands-on code.** The scripts in this repo: one concept per Python file,
   from a single API call to agents and MCP.
4. **Community guides and practice questions.** Use practice questions to
   find gaps, not to memorize answers.

### Official prep courses (Anthropic Partner Academy)

Sign in with your company email.

| Certification | Prep course |
|---|---|
| Associate – Foundations | https://anthropic-partners.skilljar.com/path/claude-certified-associate-foundations |
| Developer – Foundations | https://anthropic-partners.skilljar.com/path/claude-certified-developer-foundations |
| Developer – Professional | https://anthropic-partners.skilljar.com/path/claude-certified-developer-professional |
| Architect – Foundations | https://anthropic-partners.skilljar.com/page/claude-certified-architect-foundations-prep-courses |
| Architect – Professional | https://anthropic-partners.skilljar.com/path/claude-certified-architect-professional |

Hub page for all certifications (if a link above changes, find the current one
here): https://anthropic-partners.skilljar.com/page/partner-certifications

### Official exam guides (PDF)

- [Associate – Foundations exam guide](https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946524/Claude_Certified_Associate_-_Foundations_Exam_Guide.pdf)
- [Developer – Foundations exam guide](https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946716/Claude_Certified_Developer_-_Foundations_Exam_Guide.pdf)
- [Developer – Professional exam guide](https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794947325/Claude_Certified_Developer-Professional_Exam_Guide.pdf)
- [Architect – Foundations exam guide](https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946250/Claude_Certified_Architect_-_Foundations_Exam_Guide.pdf)
- [Architect – Professional exam guide](https://cc.sj-cdn.net/instructor/6nizmqk8tpzpfjvt6qmmav7rh/public/1794946331/Claude_Certified_Architect_-_Professional_Exam_Guide.pdf)

### Community and hands-on

Community material is unofficial.

- **This repo (hands-on code):** https://github.com/sivakcoderepo/claude-api-fundamentals
- **SkillUp Certified (topics and practice):** https://www.skillupcertified.com/anthropic
- **claude-certified-architect (Architect study guide):** https://github.com/paullarionov/claude-certified-architect
- **Matthew Purcell (practice questions):**
  [post 1](https://www.linkedin.com/feed/update/urn:li:activity:7534351068617453569/),
  [post 2](https://www.linkedin.com/feed/update/urn:li:activity:7510458715230261248/)

## My strategy

Build it, test it, close the gaps.

- **Build first: one concept per file.** I wrote 35 small Python scripts
  (the ones in this repo), from a single API call to agent loops, MCP and
  subagents. Writing it beats reading it.
- **Diagnose: practice test, then gap notes.** Every wrong answer went into a
  gap list by exam domain. I studied the list, not the test.
- **Sharpen: find the broken clause.** For each wrong option, name exactly
  which part makes it wrong. That builds the judgement the scenarios test.
- **Stack: back-to-back exams.** Overlapping domains meant each exam primed
  the next. Four exams in 12 days kept everything fresh.

It also helps to anchor each concept to something you already know from
enterprise work: an agent loop is a workflow engine, MCP is a standard
integration contract, prompt caching is a cache in front of an expensive call.

## My timeline

Four exams in 12 days, then a pause. Prep before the first exam: around 10
days.

| Date (2026) | Exam | Score | Gap |
|---|---|---|---|
| Sep 5 | Architect – Foundations | 880 | — |
| Sep 9 | Architect – Professional | 882 | +4 days |
| Sep 13 | Associate – Foundations | 950 | +4 days |
| Sep 17 | Developer – Foundations | 985 | +4 days |
| Nov 25 | Developer – Professional | 911 | +10 weeks |

The four-day gaps worked because each exam reused most of the previous one's
material.

## Recommended prep

Four steps, whatever exam you pick:

1. **Map the scope.** Read the exam guide. List every domain and task
   statement; this is your checklist.
2. **Learn from the official course.** Do the Partner Academy prep path and
   read the docs behind each domain.
3. **Build every domain once.** Write small runnable code: tool use,
   streaming, caching, an MCP server, an agent loop, an eval. (For Associate,
   hands-on use of the Claude apps is enough.)
4. **Test, log gaps, repeat.** Take timed practice sets. Book the real exam
   once you clear about 80% consistently. That's my rule of thumb for
   third-party sets, since practice sets vary in difficulty.

## Exam-day tactics

- **Read the constraint first.** Words like cheapest, lowest latency, least
  change or most secure decide which reasonable option wins.
- **Eliminate by the broken clause.** Most wrong options are right except for
  one detail. Find it and strike the option.
- **Prefer the simplest fix.** When two answers both work, the one with fewer
  moving parts is usually what's wanted.
- **Flag and move on.** Allow about two minutes a question. Mark long ones,
  finish a full pass, then come back.
- **Online proctoring:** test your room, webcam and network the day before. No
  second monitor, no translation tools.

## The one thing to remember

These exams reward people who have built with Claude, not people who have
read about it.
