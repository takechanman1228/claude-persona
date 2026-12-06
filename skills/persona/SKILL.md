---
name: persona
description: >-
  Synthetic customer research with a panel of AI personas, each answering in
  its own isolated model call. Use when the user wants to know how target
  customers would react before paying for real fieldwork: which product
  concept, message, ad headline, package, or value proposition would win; why
  customers buy, hesitate, or ignore something; who to target first; or when
  they want a reusable persona panel, synthetic focus group, or virtual survey
  for a market. Typical asks: concept test, message A/B test, "what would our
  customers think of this", "ask our target customers", pressure-test an idea,
  simulate customer interviews. Not for analyzing real interview or survey
  data.
license: MIT
compatibility: >-
  Requires Python 3.10+ and either the Claude Code CLI (claude) or the Codex
  CLI (codex) on PATH. Charts and CSV analysis need pandas, matplotlib, and
  seaborn.
metadata:
  author: Hajime Takeda
  version: "0.3.1"
---

# Persona panels for synthetic customer research

Build a panel of synthetic customers for a market, put questions or competing
options in front of them, and report what they said. Each persona answers in
its own isolated model call, so answers do not influence one another.

Results are directional: useful for narrowing options and sharpening
hypotheses before fieldwork, not a substitute for it. Say so when you report.

## What the user is asking for

Work out which of three jobs the request is. People rarely name them.

| Job | Sounds like | Needs |
|-----|-------------|-------|
| **Build a panel** | "Make me a panel of Gen Z skincare shoppers", "I need personas for meal-kit subscribers in France" | A topic and a market |
| **Ask** an open question | "Why would people ignore this ad?", "What frustrates customers about buying shoes online?" | A question and a panel |
| **Compare options** (concept test) | "Which of these three concepts wins?", "A/B these two headlines", "Would this bundle beat that one?" | 2-4 options and a panel |

A request can chain them: comparing options with no panel yet means building
one first. The shorthand `generate`, `ask`, and `concept-test` (for example
`/persona ask ...` or `$persona concept-test ...`) names the job directly.

Read the rest from the request rather than asking for it:

- **Market**: infer it from the request. If nothing indicates one, use the
  United States and say that you did.
- **Panel size**: 5 by default, 15 for a segment-driven panel, or whatever
  the user asks for. Small, well-differentiated panels beat large generic ones.
- **Audience**: when the user names one ("office workers in their 20s and
  30s"), every persona belongs to it. Spread the panel within that audience;
  the diversity rules in the reference files give way where they conflict.
- **Options to compare**: these must come from the user. If they asked to
  compare concepts without describing them, ask for the descriptions; do not
  invent the stimuli. The same goes for anything a question points at ("this
  ad", "our pricing page"): get the actual text before running.

Flags such as `--count 10`, `--market japan`, `--segments`, and
`--panel <id>` mean the same as saying so in words.
`references/command-details.md` lists them.

## Where things live

`<skill-dir>` below is the directory that contains this file. Bundled
`scripts/`, `references/`, and `templates/` sit beside it and are read-only.

Everything generated belongs in the user's working directory: panels in
`personas/<survey-id>/`, and each run in its own directory,
`outputs/<YYYY-MM-DD>/<HHMMSS>-<job>/`. The scripts resolve relative paths
against the working directory, so run them from there and address them by
full path: `python3 <skill-dir>/scripts/...`.

## What must not be improvised

Most of this skill is judgment. Four things are not, because they are what
make the output trustworthy.

1. **Personas answer through the engine, one isolated call each.** Run
   `scripts/simulate_survey.py`; do not role-play the panel yourself in this
   conversation. When one context voices several personas, later answers
   anchor on earlier ones, drift toward consensus, and share a writing style.
   The engine gives each persona a fresh process that cannot see the others,
   the conversation, or the user's project files. If the engine cannot run,
   tell the user why. Offer an in-conversation simulation only as a clearly
   labeled lower-fidelity fallback, never silently.
2. **Every new panel goes through `scripts/validate_panel.py`.** Duplicate
   names, lopsided segments, and near-identical personalities are easy to
   produce and hard to spot by eye.
3. **Existing panels are reused, never quietly replaced.** A panel is the
   fixed audience that makes two studies comparable.
4. **Counts come from `summary.json`.** Report the numbers the analysis
   computed instead of recounting by hand.

## Build a panel

First look in `personas/` for a panel whose `manifest.json` matches the topic
and market (skip `_archive/`). If one fits, propose reusing it. Otherwise
generate a new one; no confirmation is needed to start.

**Default: topic-only.** Infer three to five diversity dimensions for the
topic and market, spread the personas across them so no two are neighbors,
and generate the panel in one batch. Follow
`references/topic-only-generation-flow.md`, using
`references/persona-generation-prompt-topiconly.md` and
`references/persona-schema.md`. Each persona gets its own archetype label in
`segment`.

**Segment-driven** when the user supplies segments or a customer mix, or
asks for segments:

1. If only a topic was given, infer three or four segments with
   `references/segment-inference-prompt.md` and get the user's approval.
2. Allocate personas to segments by arithmetic, not by feel. With a customer
   mix (shares or weights), allocate in proportion: multiply each share by
   the count, round down, and hand the leftover personas to the largest
   fractional parts (12 personas at 40/35/25% is 5/4/3). If the shares do not
   add up to 100%, scale them so they do and say so. With no mix, split
   evenly: `floor(count / segments)` each, the remainder going one apiece to
   the first segments. Check the total before generating.
3. Write a sampling plan with one row per persona
   (`references/sampling-plan-prompt.md`) and confirm the row counts match.
4. Generate one segment at a time with
   `references/persona-generation-prompt.md`, passing that segment's rows and
   the names, surnames, and occupations already used so later segments do not
   repeat them.

**Save and validate.** Write each persona to
`personas/<survey-id>/<First_Last>.json` and a `manifest.json` beside them. A
survey id reads like `running-shoes-us-15p-2026-04`. The manifest fields are
shown in `references/topic-only-generation-flow.md`. A segment-driven
manifest changes `generation_mode` and adds three fields, which the validator
reads:

```json
{
  "generation_mode": "segment-driven",
  "requested_count": 12,
  "segments": [
    {"name": "Dual-Income Couples", "count": 5, "description": "Both partners work, no children..."}
  ],
  "sampling_plan": [
    {"slot": 1, "name": "Camille Renaud", "segment": "Dual-Income Couples", "age_bucket": "30s", "gender": "Female"}
  ]
}
```

Each segment's `count` is its allocation, and each sampling-plan row gets the
`name` of the persona generated for it, so the validator can check that
persona against its row. Then run:

```bash
python3 <skill-dir>/scripts/validate_panel.py --panel-dir personas/<survey-id> --requested-count <N> --json
```

A `fail` is a broken contract: fix the specific personas and validate again,
twice at most, then show the user what remains. A `warning` is worth
mentioning and does not block.

Show the panel as a compact table (name, age, gender, occupation, segment)
with a one-line QA summary. If the user only wanted a panel, stop and suggest
a question to ask it. If the panel was built for a study, continue to the run
unless a hard fail is unresolved.

## Run an ask or a concept test

**Pick the panel.** Use the one the user named. Otherwise look in `personas/`:
one match, use it and say which; several, ask which; none, then for a concept
test build one, and for an ask tell the user no panel exists yet and offer to
build one, keeping their question so it can be run afterwards.

**Write a config** as `config.json` in a new run directory, and point
`output_dir` at that directory so the config and its results stay together.

Concept test:

```json
{
  "survey_type": "concept-test",
  "panel_dir": "personas/<survey-id>",
  "output_dir": "outputs/<YYYY-MM-DD>/<HHMMSS>-concept-test",
  "topic": "Running shoes",
  "variables": {
    "category": "Running Shoes / Athletic Footwear",
    "concepts": "**A: Lightweight Comfort** — description...\n\n**B: Soft Cushion Support** — description...\n\n**C: Versatile Style** — description..."
  }
}
```

Start each option on its own line with a capital letter and a colon
(`**A: Name** — ...`). The engine reads those letters to check that every
persona picked a real option. Keep the user's wording for the options; when
an option is only a line of copy, write `**A:** <the copy>` and add nothing.

If the user is not writing in English, add `"report_language": "Japanese"`
(their language) to either config so `report.md` is written in it.

Ask:

```json
{
  "survey_type": "ask",
  "panel_dir": "personas/<survey-id>",
  "output_dir": "outputs/<YYYY-MM-DD>/<HHMMSS>-ask",
  "topic": "<manifest category>",
  "variables": {
    "category": "<manifest category>",
    "user_question": "<the user's question, in their words>"
  }
}
```

Personas see only what is in the config. If the question refers to something
from the conversation or a file (an ad, a tagline, a price list), put that
material into `user_question` along with the question.

**Run it** from the working directory:

```bash
python3 <skill-dir>/scripts/simulate_survey.py --config <config-path> --analyze
```

This fans out one isolated call per persona, validates each response,
retries failures, then writes `results.json`, `run_metadata.json`,
`summary.json`, `results.csv`, charts, and `report.md` to the run
directory. With no `backend` in the config, the engine uses the CLI of the
agent it is running under, or failing that whichever of `claude` and `codex`
is installed (`claude` first). `--dry-run` prints the first persona's prompt without calling a
model.

The engine starts that CLI as a subprocess, and each call needs the network
and the CLI's own sign-in. A host that sandboxes commands (Codex does by
default) will block it: ask for permission to run the command outside the
sandbox. Do not switch to the other backend to get around a block without
telling the user, because a different model family would then be answering.

Model choice, cost caps, effort, fallback models, and the flags that switch
off isolation or structured output are in `references/command-details.md`.
Leave them at their defaults unless the user asks, or the panel is large
enough that cost deserves a mention first.

If the script exits non-zero, read its error output and `run_metadata.json`
(`failure_stage`, `preflight.error`, `per_persona[].error`) and report what
failed before suggesting a fix. `references/troubleshooting.md` covers the
common cases. The analysis step needs pandas, matplotlib, and seaborn; if
they are missing, say so and install them with the user's consent
(`python3 -m pip install -r <skill-dir>/requirements.txt`). The persona
answers are already saved by then, so re-run only the analysis (the command
is in `references/troubleshooting.md`) instead of the whole study.

## Report the findings

The run already wrote `report.md`. Read it with `summary.json` and
`results.json`, then:

- **Check the report.** It should synthesize across personas: a direct answer
  or a preference verdict, where the panel agreed and split, what drove
  intent, and verbatims. If it reads as one paragraph per persona, or a
  section is missing or thin, rewrite it using the structures in
  `references/report-template.md`. A report that already does this stays as
  written: a shorter rewrite in your own style loses detail the user may
  want.
- **Answer in the conversation, briefly.** Lead with the answer or verdict
  and its strength, give the two or three findings the user can act on, one
  telling quote, and the path to `report.md`. Do not paste the whole report.
- **Keep the framing honest.** An ask is qualitative: describe themes, not
  preference shares. A concept test on a handful of personas is a signal:
  give raw counts beside any percentage. Say it was a synthetic panel.

## Reference files

| File | Read it when |
|------|--------------|
| `references/topic-only-generation-flow.md` | Building a default panel |
| `references/persona-generation-prompt-topiconly.md`, `references/persona-generation-prompt.md` | Generating personas |
| `references/segment-inference-prompt.md`, `references/sampling-plan-prompt.md` | Building a segment-driven panel |
| `references/persona-schema.md` | Writing or checking persona JSON |
| `references/command-details.md` | Flags, inputs and outputs per job, engine and model options |
| `references/report-template.md` | Rewriting a weak report |
| `references/troubleshooting.md` | A run or validation fails |

`references/simulation-prompt.md`, `references/adherence-check-prompt.md`,
and `templates/` are loaded by the engine; you do not need to read them to
run a study.
