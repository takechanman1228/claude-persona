# Jobs, Options, and Engine Settings

## Contents

- [Shorthand and options](#shorthand-and-options)
- [Build a panel (`generate`)](#build-a-panel-generate)
- [Ask (`ask`)](#ask-ask)
- [Compare options (`concept-test`)](#compare-options-concept-test)
- [Engine settings](#engine-settings)
- [Choosing a model](#choosing-a-model)
- [Run metadata](#run-metadata)

## Shorthand and options

Users can describe what they want in plain language or use the shorthand
`persona <job> [options] <free text>`, invoked the way their agent invokes
skills (`/persona ...` in Claude Code, `$persona ...` in Codex).

| Option | Meaning | Default |
|--------|---------|---------|
| `--count N` | Panel size | 5, or 15 with `--segments` |
| `--market MARKET` | Target market: a country code (`us`, `jp`, `uk`, `de`, `fr`, `cn`, `kr`) or a free description ("Southeast Asia", "urban Brazil") | Inferred from the request, else United States |
| `--segments` | Build a segment-driven panel | Off (topic-only) |
| `--panel ID` | Use this existing panel (`personas/<ID>/`) | Auto-detect |

Everything after the options is the research intent: the topic for
`generate`, the question for `ask`, the options to compare for `concept-test`.

## Build a panel (`generate`)

Generates personas for reuse across studies.

- **Needs**: a topic or product category. Optional: count, market, segment
  definitions or a customer mix (as JSON or in words).
- **Writes**: `personas/<survey-id>/<First_Last>.json` and `manifest.json`.

```
generate Running shoe shoppers in the US
generate --count 10 Gen Z skincare shoppers in the US
generate --segments Canned coffee drinkers in Japan
generate 10 first-time meal kit subscribers in France, based on: 38% dual income couples, 27% families with young children
```

## Ask (`ask`)

Puts one open-ended question to an existing panel: motivations, barriers,
language, emotional reactions, decision context. Useful before a concept
test to learn what matters, or after one to learn why.

- **Needs**: the question, and a panel.
- **Each persona returns**: `short_answer`, `reasoning`, `themes` (one to
  four short phrases), `emotion` (one word).
- **Writes**: `results.json`, `summary.json` (`top_signals`,
  `emotion_distribution`), `results.csv`, `report.md`.

```
ask What frustrates you most about choosing a stroller online?
ask Why would you ignore this skincare ad?
ask --panel running-shoes-us-15p-2026-04 What makes this feel overpriced?
```

## Compare options (`concept-test`)

Puts two to four options in front of the panel and asks which wins. It covers
any comparison: product concepts, message or positioning A/B tests, package
designs, competitive comparisons, feature bundles, value framing with a price.

- **Needs**: the category and the options (a name and description each), and
  a panel, which is built first if none fits.
- **Each persona returns**: `preferred_option`, `reasoning`,
  `purchase_likelihood` (1-5), `improvement`.
- **Writes**: `results.json`, `summary.json`, `results.csv`, cross-tabs or a
  persona comparison table, charts, `report.md`.

```
concept-test Evaluate 3 new canned coffee concepts
concept-test Compare 2 ad headlines for our protein bar
concept-test --market japan --count 8 Evaluate 3 new canned coffee concepts
```

## Engine settings

`scripts/simulate_survey.py --config <file>` reads these optional config
keys. Flags override the config. Omit them all for the defaults.

| Config key | Flag | Effect | Default |
|------------|------|--------|---------|
| `"backend"` | `--backend` | `auto`, `claude-cli`, or `codex-cli`. `auto` uses the CLI of the agent the script runs under, then whichever is installed | `auto` |
| `"model"` | `--model` | Model for persona calls | `sonnet` on Claude; the CLI's own default on Codex |
| `"report_model"` | — | Model for the report synthesis call only | Same as `model` |
| `"report_language"` | — | Language of the model-written `report.md`, for example `"Japanese"` | The model's choice, usually English |
| `"max_concurrency"` | `--concurrency` | Parallel persona calls | 5 |
| `"output_dir"` | — | Where the run is written | `outputs/<date>/<time>/<type>-<topic>/` |
| `"isolation"` | `--no-isolation` | Keep the user's own context out of persona calls | On |
| `"structured_output"` | `--no-structured-output` | Schema-constrained JSON responses | On |
| `"effort"` | `--effort` | Reasoning effort. Claude: `low` to `max`, not on haiku. Codex: `low`, `medium`, `high` | CLI default |
| `"fallback_model"` | `--fallback-model` | Claude only. Model to fall back to when the primary is overloaded | None |
| `"max_budget_usd_per_call"` | — | Claude only. Hard cost cap per persona call | None |
| — | `--no-adherence-check` | Skip the check that each answer fits its persona (faster, cheaper) | Check on |
| — | `--analyze` | Run the analysis and write `report.md` after the simulation | Off |
| — | `--no-report-llm` | Write the rule-based template report instead of the model-written one | Model-written for ask and concept-test |
| — | `--dry-run` | Print the first persona's prompt and the backend command; call nothing | Off |

What isolation does on each backend:

- **Claude** (`claude -p --safe-mode --tools ""`): no CLAUDE.md, plugins,
  hooks, or skills from the user's environment, and no tools.
- **Codex** (`codex exec`, read-only sandbox): the user's `config.toml`,
  `AGENTS.md`, and skills list are left out, the call runs in an empty
  directory, and Codex's coding-agent base prompt is replaced with a neutral
  one. Tools are switched off whether or not isolation is on: shell, web
  search, image viewing, connected apps, plugins, sub-agents, and MCP servers
  from the user's config (checked against Codex CLI 0.173.0).

Flags introduced by newer CLI versions are only used when the installed CLI
advertises them, so older versions keep working with fewer guarantees.

## Choosing a model

The default suits most panels. Suggest a change when the user asks about
cost or fidelity, or when the panel is large.

| Claude model | When | Notes |
|--------------|------|-------|
| `sonnet` (default) | Standard panels | Best cost balance for a fan-out |
| `haiku` | Smoke tests, very large panels | Cheapest; no `--effort` |
| `opus` | Higher fidelity | Between sonnet and fable in cost |
| `fable` | Highest fidelity, final runs | About four times sonnet's cost, slower turns; pair with `"fallback_model": "sonnet"` |

A cheap upgrade is `"report_model": "fable"` with the fan-out left on sonnet:
one extra-capable call writes the report.

On Codex, pass any model id the `codex` CLI accepts with `--model`; with none,
Codex uses its configured default.

## Run metadata

`run_metadata.json` (`schema_version` 3) records the backend, the requested
model (`resolved_model`), per-persona latency, attempts, adherence scores,
and token totals. On Claude it also records `total_cost_usd`, per-persona
`cost_usd`, and `actual_model_ids`, the exact model ids that served the run.
Codex reports token counts but no cost or model ids.

On failure it records `failure_stage` and the error for the preflight call
and for each persona.
