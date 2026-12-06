# Commands

You do not need commands. Describe what you want and the agent picks the
job:

- "Build me a panel of Gen Z skincare shoppers in the US."
- "Ask the panel what frustrates them about choosing skincare."
- "Which of these three concepts would they pick? A: ... B: ... C: ..."

The shorthand below names the job directly. Invoke it the way your agent
invokes skills: `/persona-skills:persona ...` for the Claude Code plugin
(`/persona ...` for a script or manual install), `$persona ...` in Codex.

## Jobs

| Job | Use it to decide... | You provide | Returns | Demo |
|-----|---------------------|-------------|---------|------|
| `generate` | who to talk to | a topic, optionally a size and market | persona JSON files and a manifest | [panel](../demo/genz-skincare/README.md#step-1-build-panel) |
| `ask` | why customers do what they do | an open question | themes, verbatims, `report.md` | [genz-skincare](../demo/genz-skincare/README.md) |
| `concept-test` | which concept, message, design, or bundle wins | two to four options | preference counts, splits, `report.md` | [running-shoes](../demo/running-shoes/README.md) |

## Examples

```
/persona generate --count 15 Running shoes
/persona ask What frustrates you most about buying running shoes online?
/persona concept-test Compare 2 ad headlines for our new energy drink
/persona concept-test --market japan Evaluate 3 new canned coffee concepts
```

## Options

| Option | Meaning | Default |
|--------|---------|---------|
| `--count N` | panel size | 5, or 15 with `--segments` |
| `--market MARKET` | target market (codes like `us`, `japan`, `uk`, or free text) | inferred from the request, else `us` |
| `--segments` | build the panel from segments | off |
| `--panel ID` | use an existing panel | auto-detect |

## Engine options

The engine can also be run directly:

```bash
python3 skills/persona/scripts/simulate_survey.py --config <config.json> --analyze
```

| Flag | Config key | Meaning | Default |
|------|------------|---------|---------|
| `--backend` | `"backend"` | `auto`, `claude-cli`, or `codex-cli` | `auto` |
| `--model` | `"model"` | simulation model | `sonnet` on Claude, CLI default on Codex |
| `--effort` | `"effort"` | reasoning effort | CLI default |
| `--no-isolation` | `"isolation": false` | let persona calls see your own context | isolated |
| `--no-structured-output` | `"structured_output": false` | disable schema-constrained responses | enabled |
| `--fallback-model` | `"fallback_model"` | Claude only: fallback when overloaded | none |
| — | `"max_budget_usd_per_call"` | Claude only: per-call cost cap | none |
| — | `"report_model"` | model for report synthesis | same as simulation |

The full table is in
[`skills/persona/references/command-details.md`](../skills/persona/references/command-details.md).

## Output contract

Every full run produces:

- `results.json`: canonical persona responses
- `run_metadata.json`: backend, model, token usage, latency, adherence, and
  failure stage; on Claude also cost (`total_cost_usd`) and the exact serving
  model ids (`actual_model_ids`)
- `summary.json`: aggregated metrics for the study
- `report.md`: narrative report
- `results.csv` and charts when analysis is enabled
