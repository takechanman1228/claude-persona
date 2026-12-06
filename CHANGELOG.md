# Changelog

## [0.3.1] - 2026-12-06

Fixes found by the first CI run and its review, on the day 0.3.0 went out.

### Fixed
- **A run where fewer than half the personas answered now fails.** It
  printed "Analysis skipped" but went on to analyze the partial answers and
  exited 0. It now exits non-zero and leaves `results.json` and
  `run_metadata.json` (`failure_stage: "insufficient_responses"`) for
  inspection.
- **Non-ASCII panels no longer depend on the locale.** Files, pipes to the
  CLIs, and the scripts' own output are UTF-8 everywhere. Under a non-UTF-8
  locale (Windows by default, or `LC_ALL=C`) loading a panel with accented or
  Japanese text raised `UnicodeDecodeError`.
- **Installers say why a download failed** instead of stopping silently, and
  `install.ps1` no longer aborts under Windows PowerShell 5.1 when git or pip
  writes progress to stderr.

### Changed
- `SKILL.md` tells the agent to leave a complete `report.md` as written. In
  a Codex run the agent replaced a full report with a shorter one of its own.

### Tests
- CI on every pull request: the test suite on Linux, macOS and Windows, both
  installers (PowerShell 7 and Windows PowerShell 5.1), static checks, and
  `claude plugin validate`. No model calls.
- `tests/test_end_to_end.py` runs the engine as a process against a stand-in
  `claude` / `codex` and checks isolation, one call per persona, retries,
  regeneration after a failed persona check, and the failure paths.
- `tests/test_published_material.py` checks the published demos against
  their panels, summaries and configs, and re-runs the analysis on each.

### Compatibility
- Installing with a skills installer under Antigravity (Gemini) is
  documented and was verified end to end.
- `install.ps1` ran for the first time on Windows, in CI. The engine itself
  is still unverified against real CLIs on Windows.

## [0.3.0] - 2026-12-06

The skill now follows the open Agent Skills format, runs under Codex as well
as Claude Code, and is written to be picked up from a plain-language request
instead of a slash command.

### Breaking
- **The plugin is now `persona-skills`** (was `claude-persona`). Plugin
  names starting with `claude-` are reserved and fail
  `claude plugin validate`. The skill is still `persona`, the marketplace is
  still `claude-persona`, and the repository URL is unchanged.
  `marketplace.json` carries a `renames` entry, so existing Claude Code
  installs migrate when the marketplace updates. New installs use
  `/plugin install persona-skills@claude-persona`; the namespaced call is
  `/persona-skills:persona`.
- **Repository layout**: `scripts/`, `references/`, `templates/`, and
  `requirements.txt` moved into `skills/persona/`, so the skill directory is
  self-contained. Direct script calls become
  `python skills/persona/scripts/simulate_survey.py ...`. The root
  `requirements.txt` still works and points at the skill's file.
- `install.sh` / `install.ps1` copy only `skills/persona/`; they no longer
  copy `demo/`, `docs/`, or the README into the skills folder.

### Features
- **Codex support.** Install with
  `codex plugin marketplace add takechanman1228/claude-persona` then
  `codex plugin add persona-skills@claude-persona`, or with
  `npx skills add` / `gh skill install` / `install.sh --codex`. New
  manifests: root `plugin.json`, `.agents/plugins/marketplace.json`, and
  `skills/persona/agents/openai.yaml`.
- **Working `codex-cli` backend.** The backend that shipped in 0.2.0 failed
  on every structured call: Codex sends `--output-schema` in OpenAI strict
  mode, which rejected the engine's schemas. Schemas are now converted with
  `to_strict_schema()`, and schemas that cannot be expressed strictly fall
  back to text extraction plus validation.
- **Context isolation on Codex**, matching `claude --safe-mode`: persona and
  report calls run with `--ignore-user-config`, without `AGENTS.md` or the
  skills list, in an empty working directory, and with Codex's coding-agent
  base prompt replaced by a neutral one. `--no-isolation` /
  `"isolation": false` turns the context part off. Tools stay off either
  way (`CODEX_NO_TOOLS_OVERRIDES`): shell, web search, image viewing,
  connected apps, plugins, sub-agents, and MCP servers from the user's
  config.
- A plugin icon (`skills/persona/assets/icon.svg` / `.png`), referenced from
  the Claude Code and Codex manifests and the skill's `agents/openai.yaml`.
- `"report_language"` in the config (`--language` on `analyze_results.py`)
  writes the model-written report in the user's language.
- `validate_panel.py` accepts the `"teens"` and `"60s+"` age buckets that the
  sampling-plan prompt prescribes; they used to hard-fail slot adherence as
  unparseable.
- **Token usage on Codex** is read from `codex exec --json` events and
  recorded in `run_metadata.json`. Codex does not report cost or serving
  model ids, so those stay empty.
- `"effort"` maps to Codex `model_reasoning_effort` for `low`, `medium`, and
  `high`.
- The `backend` default `auto` is now what the skill uses, so a run uses the
  CLI of the agent it is hosted in.
- **Trigger evals** in `evals/` for `claude plugin eval`: five requests that
  should load the skill (two in Japanese, none naming it) and four near
  misses that should not.

### Changed
- **`SKILL.md` rewritten**: 674 lines to about 240. It is organized around
  three jobs (build a panel, ask, compare options) recognized from natural
  language, states the four things that must not be improvised with the
  reason for each, and leaves the rest to the agent. Argument-parsing rules
  and inlined report templates moved out; report structures are in
  `references/report-template.md` and failure handling in
  `references/troubleshooting.md`.
- The skill `description` leads with the situations a user describes rather
  than the feature list, and says what the skill is not for.
- Frontmatter uses only Agent Skills spec fields. Removed `argument-hint`,
  the misspelled `user-invokable` (it was being ignored), and
  `compatibility: claude-code`.
- The market is inferred from the request before defaulting to the United
  States. A panel built for a study no longer waits for approval before the
  run unless validation has an unresolved hard fail.
- Run configs are written as `config.json` inside the run's own directory.
- The concept-test response schema now types `purchase_likelihood` and
  `improvement` (previously unconstrained).
- The concept-test question no longer says "three concepts" and "A, B, or C",
  so two- and four-option tests read correctly.
- A failed Codex call reports the CLI's error line instead of the first
  thousand characters of the echoed prompt.

### Removed
- `references/directory-structure.md` (out of date; superseded by
  `docs/ARCHITECTURE.md`). `references/test-cases.md` moved to
  `docs/TESTING.md`.

### Compatibility
- No change to the config contract or to `run_metadata.json`
  (`schema_version` 3). Existing panels and results work unchanged.
- Verified against Claude Code CLI 2.1.334 and Codex CLI 0.173.0.

## [0.2.0] - 2026-06-11

Refresh for Claude Code CLI 2.1.x and the Claude Fable 5 model family.
All new CLI flags are capability-detected (`claude --help` is probed once
per process), so older CLI versions automatically degrade to the exact
0.1.0 command line.

### Features
- **Structured outputs** (`--json-schema`): persona responses are now
  validated server-side against the per-survey-type JSON schema and
  returned as a parsed `structured_output` object. Eliminates JSON
  extraction failures and validation retries (typical runs now complete
  with `attempts: 1` for every persona). Costs ~+1.8k input tokens per
  call; offset by removed retry round-trips. Opt out per run with
  `--no-structured-output` or `"structured_output": false`.
- **Context isolation** (`--safe-mode`): persona subprocesses and LLM
  report calls no longer load CLAUDE.md files, plugins, hooks, or skills
  from the surrounding environment — extending the agent-separation
  bias guarantee to the user's own project context. Opt out with
  `--no-isolation` or `"isolation": false`.
- **Cost and exact model attribution**: `run_metadata.json` is now
  `schema_version: 3` (additive) with `total_cost_usd`,
  `actual_model_ids` (the full model IDs that actually served the
  calls, e.g. `claude-sonnet-4-6` — `resolved_model` keeps the
  requested alias), per-persona `cost_usd`, cache token totals
  (`total_cache_creation_input_tokens` / `total_cache_read_input_tokens`),
  and the resolved `runtime_options`. Pre-0.2.0 metadata recorded only
  the alias. Token accounting now also accumulates across validation
  retries and adherence/regeneration calls instead of keeping only the
  last attempt.
- **Model strategy knobs** (all optional config keys / CLI flags):
  `"fallback_model"` / `--fallback-model` (automatic fallback when the
  primary model is overloaded — recommended pairing for `fable`/`opus`
  fan-outs), `"effort"` / `--effort` (low/medium/high/xhigh/max; not
  supported by haiku), `"max_budget_usd_per_call"` (per-subprocess hard
  cost cap). Claude Fable 5 works via `--model fable` or
  `"model": "fable"`; the default simulation model remains `sonnet`.
- `analyze_results.py` accepts `--no-isolation` and `--effort` for the
  LLM report call; `simulate_survey.py --analyze` forwards them.
- New example config: `configs/running-shoes-fable-concept-test.json`
  (fable fan-out with sonnet fallback and a per-call budget cap).
- **Demos regenerated on `claude-sonnet-4-6`** with the 0.2.0 engine —
  every published demo result now carries exact model attribution and
  cost in its `run_metadata.json`, and demo READMEs match the committed
  results. New `docs/MODEL-COMPARISON.md` documents result stability
  across three model generations (84–100% persona-level agreement;
  zero winner changes).

### Compatibility
- No breaking changes to the config contract; every new key defaults to
  prior behavior. Existing `run_metadata.json` consumers are unaffected
  (all new metadata fields are additive).
- Verified against Claude Code CLI 2.1.173. The legacy flag set
  (`--output-format json --tools "" --no-session-persistence`) is
  unchanged and still used on older CLIs.

## [0.1.0] - 2026-04-21

Initial public pre-release. Versioning corrected from the previously
tagged 1.0.0 / 1.1.0 internal milestones, which were never published
as a GitHub Release. All notes below describe the functionality that
ships in this first pre-release.

### Features
- Agent-separated persona simulation via `claude -p` subprocesses
  (one isolated context per persona) with up to 3 validation retries.
- Public survey surface: `concept-test`, `generate`, and `ask`.
- Panel generation with market-specific personas (`--market` option)
  and `validate_panel.py` quality gate (11 checks: count, name
  uniqueness, segment balance, occupation/surname diversity, geo
  spread, age spread, gender distribution, Big Five cosine similarity,
  slot-plan adherence).
- Analysis pipeline (`analyze_results.py`): CSV exports,
  cross-tabulations, charts (matplotlib/seaborn), and markdown
  reports.
- Survey-type-specific LLM report prompts:
  - `ASK_REPORT_SYSTEM_PROMPT` — Direct Answer, Where They Agreed /
    Differed, semantically-clustered Top Signals, no-occurrence
    emotion observations.
  - `CONCEPT_TEST_REPORT_SYSTEM_PROMPT` — Preference Verdict,
    Segment / Profile Splits, Purchase-Intent Drivers, cross-persona
    Per-Concept Strengths & Weaknesses, clustered Improvement Themes.
  - `GENERIC_REPORT_SYSTEM_PROMPT` retained as fallback for other
    survey types.
- `simulate_survey.py --analyze` defaults to LLM-based `report.md`
  for `ask` and `concept-test` when running on `claude-cli`; pass
  `--no-report-llm` to force the rule-based template.
- Rule-based report truncation relaxed and made sentence-aware
  (verbatims 240 → 600, ask short answers 200 → 400, concept
  reasoning 320 → 600, concept improvements 180/220 → 300/400).
- Rich synthesis demo reports for `running-shoes`, `genz-skincare`,
  and `japan-meeting-ai`.
- Installer scripts (`install.sh`, `install.ps1`) and plugin /
  marketplace manifests for `/plugin marketplace add`.

### Known limitations
- Public survey surface is limited to `concept-test`, `generate`, and
  `ask`. The engine internally supports `brand-map`, `price-test`,
  `usage-habits`, and `survey`, but these are not exposed in v0.1.0.
