# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

An agent skill (`persona`) inspired by TinyTroupe that builds market-specific persona panels and pressure-tests product concepts before fieldwork. It generates diverse personas, simulates independent responses via one isolated `claude -p` or `codex exec` subprocess per persona, analyzes results, and produces research reports.

It ships as the `persona-skills` plugin for Claude Code and Codex. The GitHub repository keeps the name `claude-persona`; the plugin was renamed in 0.3.0 because plugin names starting with `claude-` are reserved.

## Repository Layout

The skill is self-contained in `skills/persona/` (`SKILL.md`, `scripts/`, `references/`, `templates/`, `agents/openai.yaml`, `requirements.txt`). Keep it that way: every install route (Claude plugin, Codex plugin, `npx skills`, `gh skill`, `install.sh`) copies that one directory, so anything the skill needs at run time must live inside it. `demo/`, `docs/`, `tests/`, and `evals/` are repository-only.

Manifests that must agree on name and version (checked by `tests/test_packaging.py`):

- `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` (Claude Code)
- `plugin.json` at the root and `.agents/plugins/marketplace.json` (Codex)
- `metadata.version` in `skills/persona/SKILL.md`, and `VERSION` in `install.sh` / `install.ps1`

The marketplace name stays `claude-persona`; `renames` in `.claude-plugin/marketplace.json` migrates old installs and is append-only.

## Editing SKILL.md

`SKILL.md` is deliberately short and written for any host agent. Keep it that way:

- Frontmatter uses only the six Agent Skills spec fields (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`). Host-specific fields break portability.
- No host-specific wording in the body ("the agent", not "Claude"); refer to bundled files relative to `<skill-dir>`.
- State goals and reasons; reserve hard rules for the four listed under "What must not be improvised". Detail belongs in `references/`.
- After changing `description`, run the trigger evals (`claude plugin eval .`, see `docs/TESTING.md`).

## Common Commands

```bash
# Run all tests (no external dependencies needed)
python -m pytest tests/ -q

# Run a single test file
python -m pytest tests/test_simulate_survey.py -q

# Run a single test
python -m pytest tests/test_simulate_survey.py::ValidateResponseTests::test_accepts_canonical_nested_concept_response -q

# Run survey simulation (requires claude CLI authenticated)
python skills/persona/scripts/simulate_survey.py --config demo/running-shoes/concept-test/config.json

# Dry-run (preview prompts without executing)
python skills/persona/scripts/simulate_survey.py --config demo/running-shoes/concept-test/config.json --dry-run

# Run with analysis + LLM report
python skills/persona/scripts/simulate_survey.py --config demo/running-shoes/concept-test/config.json --analyze --report-llm

# Run with a different model (aliases or full IDs; e.g. Claude Fable 5)
python skills/persona/scripts/simulate_survey.py --config ... --model fable --fallback-model sonnet

# Run analysis only on existing results
python skills/persona/scripts/analyze_results.py --input outputs/.../results.json --survey-type concept-test

# Run on Codex instead of Claude
python skills/persona/scripts/simulate_survey.py --config ... --backend codex-cli

# Validate the plugin manifests, and run the trigger evals (uses model calls)
claude plugin validate .
claude plugin eval . --runs 1 --ablation none

# Install analysis dependencies (only needed for analyze_results.py)
pip install pandas matplotlib seaborn
```

## Architecture

### 3-Step Workflow (maps to TinyTroupe)

| Step | Skill | TinyTroupe equivalent |
|------|-------|----------------------|
| 1. Build Panel | Panel Builder generates diverse personas | TinyPersonFactory |
| 2. Run Concept Test | Simulation Engine runs agent-separated interviews | TinyWorld |
| 3. Review Findings | Analysis Pipeline produces report + charts | Extract & Analyze |

### Three-Script Engine

All runtime logic lives in `skills/persona/scripts/`. There is no `src/` package — scripts import each other via `sys.path` manipulation.

1. **`simulate_survey.py`** (1500 lines) — The main entry point. Loads config JSON, loads personas from `panel_dir`, builds per-persona prompts from templates, fans out parallel `claude -p` or `codex exec` subprocesses, validates JSON responses, retries failures, and saves `results.json` + `run_metadata.json`.

2. **`analyze_results.py`** (1400 lines) — Reads `results.json`, normalizes response structures, generates CSV exports, cross-tabulations, charts (matplotlib/seaborn), and a markdown report. Can use an LLM backend for narrative report generation or fall back to deterministic Python templates.

3. **`llm_backends.py`** — Backend abstraction for `claude-cli` and `codex-cli`. For Claude: command construction (`_build_claude_print_command()`), defensive envelope parsing (`_parse_claude_envelope()`, `structured_output` preferred, text extraction as fallback), and capability detection (`detect_claude_capabilities()` greps `claude --help` once per process). For Codex: `_build_codex_exec_command()` (read-only sandbox, tools off, user config / AGENTS.md / skills list excluded when isolated, base prompt replaced via `model_instructions_file`), `to_strict_schema()` (closes a schema for OpenAI strict structured output, or returns None so the call falls back to text extraction), and `_parse_codex_events()` (token usage from `--json` events). The `"auto"` backend infers which CLI is hosting the run from environment markers.

4. **`validate_panel.py`** (663 lines) — Panel quality gate. Runs 11 checks against a generated panel: count vs. requested, name uniqueness, segment balance, occupation/surname diversity, geo spread, age spread, gender distribution, Big Five cosine similarity (flags pairs ≥ 0.98), and slot-plan adherence. Returns structured JSON via `--json`; exits non-zero on any hard fail. Called automatically after panel generation; can also be run standalone for diagnosis.

### Data Flow

```
Config JSON (e.g., demo/running-shoes/concept-test/config.json; paths resolve against the working directory)
    ↓ specifies survey_type, panel_dir, variables, backend
Persona JSONs (personas/{survey-id}/*.json + manifest.json)
    ↓ loaded via manifest.json's persona_files list
Profile Extraction (full ~300-line persona → ~40-line simulation profile)
    ↓ topic-relevant fields selected, verbose fields dropped
Per-Persona Prompt (simulation-prompt.md + template + profile + variables)
    ↓ each persona gets an independent claude -p / codex exec subprocess
Response Validation (validate_response checks required keys per survey type)
    ↓ retries up to 3 times on validation failure
results.json + run_metadata.json (outputs/{date}/{time}/{survey_type}/)
    ↓ analyze_results.py
report.md, results.csv, summary.json, charts (same output dir)
```

### Config JSON Structure

```json
{
  "survey_type": "concept-test",
  "panel_dir": "personas/{survey-id}",
  "topic": "Research topic",
  "variables": { "category": "...", "concepts": "..." },
  "output_dir": "outputs/...",
  "backend": "claude-cli|codex-cli|auto",
  "model": "sonnet",
  "max_concurrency": 5,

  "report_model": "fable",
  "fallback_model": "sonnet",
  "effort": "medium",
  "max_budget_usd_per_call": 0.5,
  "structured_output": true,
  "isolation": true
}
```

The keys below the blank line are optional (added in 0.2.0) and default to
current behavior when omitted: `structured_output` (claude `--json-schema` /
codex `--output-schema`, default true), `isolation` (claude `--safe-mode` /
codex `--ignore-user-config` plus an empty working directory, default true),
`effort`, and the Claude-only `fallback_model` / `max_budget_usd_per_call`
(omitted unless set). `backend` defaults to `auto`.
On Claude, model accepts any alias (`sonnet`, `haiku`, `opus`, `fable`) or full
model ID; `fable` (Claude Fable 5) costs ~4x sonnet per run.

The `variables` dict gets substituted into survey templates via `{{key}}` placeholders. The primary variable for concept-test is `concepts`.

Note: The engine internally supports additional survey types (brand-map, price-test, usage-habits, survey) but the public surface exposes only `generate`, `ask`, and `concept-test`.

The `--market` option (default: `us`) controls persona geography. The SKILL.md orchestrator passes the resolved market name as `{{market}}` to generation prompt templates, which instruct the LLM to use local names, cities, currency, and cultural behaviors. The manifest.json stores the market for panel reuse matching.

### Persona Panel Structure

Each panel lives in `personas/{survey-id}/` with a `manifest.json` that lists `persona_files`. Individual persona JSONs follow the schema in `skills/persona/references/persona-schema.md` — nested under a `persona` top-level key with fields like `name`, `age`, `occupation`, `personality.big_five`, `style`, `preferences`, etc.

The `segment` and `segment_id` fields sit at the top level (sibling to `persona`), not nested inside it.

### Survey Templates

Templates in `skills/persona/templates/` define survey questions with `{{variable}}` placeholders. Each survey type maps to a specific template file via `SURVEY_TYPE_MAP` in `simulate_survey.py`. The template content gets substituted into the simulation prompt's `{SURVEY_QUESTIONS}` placeholder.

### Response Validation

`validate_response()` in `simulate_survey.py` enforces survey-type-specific required keys (defined in `REQUIRED_RESPONSE_KEYS`). All responses must be nested inside a `responses` dict — top-level response keys are rejected. `analyze_results.py` has a `normalize_result_entry()` that handles legacy top-level format for backward compatibility during analysis.

### Test Structure

Tests use `unittest` with a custom `load_module()` helper that imports scripts via `importlib.util.spec_from_file_location` (since scripts aren't a proper package). Tests cover validation logic, response normalization, cross-tab correctness, backend resolution, and persona schema validation against demo fixtures.

## Key Conventions

- **Canonical output format**: Results are always `[{"name": "...", "segment": "...", "age": N, "gender": "...", "occupation": "...", "responses": {...}}]`
- **Backend default model**: `claude-cli` defaults to `"sonnet"`; `codex-cli` has no default model (the CLI's own default applies)
- **Structured output first**: claude-cli calls pass the per-survey-type schema via `--json-schema` and read `structured_output` from the envelope; codex-cli calls pass the strict form of the schema via `--output-schema` when `to_strict_schema()` can express it. `extract_json_from_text()` remains the fallback for older CLIs, refusals, and schemas with free-form maps
- **Context isolation**: persona subprocesses and report calls run isolated by default (`claude --safe-mode`; codex `--ignore-user-config`, no AGENTS.md or skills list, empty working directory) so the user's own context never enters persona context (`"isolation": false` / `--no-isolation` to disable)
- **Model attribution**: `run_metadata.json` (schema_version 3) records the requested alias as `resolved_model` AND the exact serving model IDs as `actual_model_ids`, plus `total_cost_usd`, per-persona `cost_usd`, and cache token totals
- **Capability gating**: never hard-require a new CLI flag — emit it only when `detect_claude_capabilities()` / `detect_codex_capabilities()` saw it in the CLI's help. Codex `-c key=value` overrides need no gating because unknown keys are ignored
- **Profile extraction**: Full personas are compressed before simulation via `extract_simulation_profile()` — keeps response-driving fields (Big Five, style, topic-relevant interests) and drops verbose biography
- **Prompt construction**: `build_single_persona_prompt()` transforms the multi-persona `simulation-prompt.md` template into single-persona format at runtime via string replacements
- **`skills/persona/references/`** contains prompt templates and schema docs read by both the host agent (via SKILL.md) and the Python scripts — treat these as the source of truth for prompt engineering
