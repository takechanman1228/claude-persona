![claude-persona](assets/claude-persona-logo.png)

# claude-persona

[![Agent Skill](https://img.shields.io/badge/Agent%20Skills-compatible-blue)](https://agentskills.io)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-blue)](docs/INSTALLATION.md#claude-code)
[![Codex](https://img.shields.io/badge/Codex-plugin-blue)](docs/INSTALLATION.md#codex)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)](skills/persona/requirements.txt)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Agent skills for synthetic customer research, persona simulation, and
concept testing, inspired by
[TinyTroupe](https://github.com/microsoft/TinyTroupe). The `persona` skill
generates a diverse panel of AI personas, interviews each one separately, and
delivers a structured research report in one flow. It runs in **Claude Code**
and **Codex**.

Each persona answers in its own isolated model call (`claude -p` or
`codex exec`), with your own instructions, plugins, and project files kept
out of it and the response constrained to a schema: no inter-persona bias, no
project-context leakage, no JSON parsing flakiness. Every run records its
token usage, and on Claude its cost and the exact model IDs that served it.


## Who This Is For
- Marketers who need fast qualitative signal before paying for fieldwork
- Product managers testing concepts, messaging, packaging, or feature bundles
- Marketing data scientists, UX researchers, and strategy teams who want a reusable synthetic audience panel

## Quick Start
### Install

**Claude Code**

```
/plugin marketplace add takechanman1228/claude-persona
/plugin install persona-skills@claude-persona
```

**Codex**

```bash
codex plugin marketplace add takechanman1228/claude-persona
codex plugin add persona-skills@claude-persona
```

Restart the agent after installing. Other routes (`npx skills add`,
`gh skill install`, an install script, manual copy) are in
[Installation](docs/INSTALLATION.md).

> The plugin was called `claude-persona` before 0.3.0. Existing Claude Code
> installs migrate to `persona-skills` when the marketplace updates.

### Just ask

You don't need a command. Describe what you want to learn and the skill
loads on its own:

> We have three concepts for a Gen Z skincare line. Before we pay for a
> survey, which one would our target customers pick, and why?

To call it explicitly, use `/persona-skills:persona ...` in Claude Code or
`$persona ...` in Codex. The examples below use the short form `/persona`,
which is what a script or manual install gives you.

### Run a Study

**Step 1 — Build a persona panel**

```
/persona generate 10 Gen Z skincare shoppers in the US
```

10 diverse personas spanning different skincare attitudes:

| Name | Age | Segment |
|------|-----|---------|
| Mia Nakamura | 22 | Routine Devotee |
| Tyler Kowalski | 19 | Skincare Skeptic |
| Sofia Gutierrez | 26 | Budget Beauty Maven |
| ... | | |

[Full panel (10 personas)](demo/genz-skincare/README.md#step-1-build-panel)

Other examples: `Moms with babies shopping for strollers in the US`,
`High income travelers choosing luxury hotels in Europe`,
`10 first-time meal kit subscribers in France, based on: 38% dual income couples, 27% families with young children`

**Step 2 — Explore motivations (optional but recommended)**

```
/persona ask What frustrates you most about choosing skincare products?
```

Top themes surfaced:
- Ingredient and formula opacity — no concentrations, proprietary blends
- Greenwashing and legally meaningless claims ("clean", "clinically proven")
- Research burden pushed onto consumers — Reddit and INCIDecoder homework
- Information and choice overload, producing paralysis or disengagement
- Prestige pricing on identical actives

**Step 3 — Run a concept test**

```
/persona concept-test Compare 3 skincare concepts for Gen Z.

A: Acne Control Serum — fights breakouts with clinically proven actives
B: Barrier Repair Cream — strengthens skin barrier, reduces redness
C: Glow Boosting Toner — everyday radiance, brightens skin tone
```

Results:
- **A: Acne Control Serum** — 4/10 (40%) first choice
- **B: Barrier Repair Cream** — 4/10 (40%) first choice
- **C: Glow Boosting Toner** — 2/10 (20%) first choice
- **Purchase likelihood**: mean 3.2/5, range 1–5

A dead heat — each concept appeals to a distinct attitudinal cluster.
Barrier repair won ingredient-conscious personas, acne control the
problem-driven (and the skeptics, with low intent), and glow toner the
smallest-but-most-enthusiastic camp.

See the [full demo with verbatims](demo/genz-skincare/README.md).


## Demos

The repository ships four complete demos with pre-generated personas and full results.

- [Demo: Gen Z Skincare Concept Test](demo/genz-skincare/README.md) — 10 personas, 3 skincare concepts
- [Demo: Running Shoes Concept Test](demo/running-shoes/README.md) — 15 personas, 3 shoe concepts
- [Demo: France Meal Kit Concept Test](demo/france-mealkit/README.md) — 10 personas, France market, based on existing customer data
- [Demo: Japan AI Meeting Notes SaaS](demo/japan-meeting-ai/README.md) — 10 personas, B2B SaaS, Japan market

The main results were generated on `claude-sonnet-4-6` (June 2026). Each demo
also ships a **full-Fable edition** in `demo/{case}/fable/` — a separate panel
*generated by* `claude-fable-5` and *answered by* `claude-fable-5`, so you can
compare the two model generations side by side on the same brief. The exact
serving model is recorded in every `run_metadata.json` (`actual_model_ids`)
and every fable panel manifest (`generated_by`).

## Why Trust the Results?

We re-ran every demo across three Claude model generations and tracked each
persona individually: **84–100% of personas gave the same answer regardless
of model**, a repeated Claude Fable 5 run reproduced persona-level choices
100%, and no demo's winning concept ever changed. Responses are driven by
the persona definitions, not model noise — and because each persona answers
in an isolated subprocess that can't see your project files, your own
context can't bias them either. Full data:
[model sensitivity study](docs/MODEL-COMPARISON.md).



## Installation Details

- Claude Code or the Codex CLI
- Python 3.10+
- `pandas`, `matplotlib`, and `seaborn` for the analysis pipeline


## Documentation

- [Installation](docs/INSTALLATION.md)
- [Commands](docs/COMMANDS.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Testing](docs/TESTING.md)
- [Model Sensitivity Study](docs/MODEL-COMPARISON.md)

## Project Structure

```text
claude-persona/
├── skills/persona/             # the skill, self-contained
│   ├── SKILL.md
│   ├── scripts/                # simulation engine, analysis, panel validation
│   ├── references/             # prompts, schemas, report structures
│   ├── templates/              # survey question templates
│   └── agents/openai.yaml      # Codex display metadata
├── .claude-plugin/             # Claude Code plugin + marketplace
├── plugin.json                 # portable plugin manifest (Codex)
├── .agents/plugins/            # Codex marketplace
├── evals/                      # trigger evals (claude plugin eval)
├── demo/                       # each case: sonnet results + fable/ edition
│   ├── running-shoes/
│   ├── genz-skincare/
│   ├── france-mealkit/
│   └── japan-meeting-ai/
├── docs/
└── tests/
```

Generated panels (`personas/`) and results (`outputs/`) are created in your
own working directory when you run the skill, not inside this repository.


## How It Compares to TinyTroupe

`claude-persona` is inspired by [TinyTroupe](https://github.com/microsoft/TinyTroupe) but takes a different approach.

|  | TinyTroupe | claude-persona |
|--|-----------|----------------|
| **Setup** | Python library + OpenAI API key | Agent skill for Claude Code and Codex — no extra API key needed |
| **Interface** | Write Python code (define agents, call functions, manage execution order) | Plain-language requests, or shorthand (`/persona generate ...`, `/persona concept-test ...`) |
| **Focus** | General-purpose agent simulation | Marketing research: concept tests, messaging tests, packaging, feature bundles |

If you already work in Claude Code or Codex and want quick concept research without writing code or managing a separate API key, `claude-persona` is the faster path.

## License

MIT
