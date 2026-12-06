# Troubleshooting

## Skill does not appear after install

Restart the agent. New skills are detected at startup.

Installed as a Claude Code plugin, the skill is namespaced:

```
/persona-skills:persona concept-test Running shoes: 3 concepts
```

`/persona` works when the skill was copied into `~/.claude/skills/` by the
install script. In Codex, call it as `$persona`.

## The plugin was called `claude-persona`

It was renamed `persona-skills` in 0.3.0, because plugin names starting with
`claude-` are now reserved. Update the marketplace
(`/plugin marketplace update claude-persona`) and Claude Code migrates the
install. If it then reports the plugin is not cached, run `/reload-plugins`.

## `ModuleNotFoundError: pandas` or chart libraries missing

Install analysis dependencies:

```bash
python3 -m pip install --user pandas matplotlib seaborn
```

`report.md` generation is tied to the analysis pipeline, so missing Python
dependencies usually block the full end-to-end flow.

## On Codex the run fails with `Operation not permitted`

Codex runs commands in a sandbox by default, and the engine's persona calls
(`codex exec` or `claude -p` subprocesses) cannot start or reach the network
from inside it. When Codex asks to run the command outside the sandbox,
approve it, or start Codex with full access for the session. The simulation
itself only reads the panel and writes to the run directory.

## `failure_stage: "preflight"` in `run_metadata.json`

The backend was not reachable before persona fan-out began.

Check:

- `claude` (or `codex`) is installed and signed in
- the selected backend is available on `PATH`
- the environment allows outbound model calls

## Runs bill API credits instead of my Claude subscription / `Credit balance is too low`

If `ANTHROPIC_API_KEY` is exported in your shell, the `claude` CLI uses it in
preference to your claude.ai subscription login — every persona subprocess
then bills the API key's workspace credits. When those credits run out, all
calls fail with a 400 `Credit balance is too low` even though your
subscription is fine.

Diagnose:

```bash
claude auth status   # "apiKeySource": "ANTHROPIC_API_KEY" means the env var is winning
```

Fix — unset the key for persona runs so the CLI falls back to your
subscription login:

```bash
env -u ANTHROPIC_API_KEY python3 skills/persona/scripts/simulate_survey.py --config ...
```

or remove the export from your shell profile if you don't need it elsewhere.

## `--json-schema` or `--safe-mode` rejected by the CLI

These flags are emitted only when `claude --help` advertises them, so an
`unknown option` error normally cannot happen. If it does (e.g. a wrapper
script intercepts `claude --help`):

- disable per run: `--no-structured-output` and/or `--no-isolation`
- or persistently in the config: `"structured_output": false`, `"isolation": false`

If the API rejects one specific survey schema, the engine automatically
retries that call once without `--json-schema` and falls back to text
extraction — look for `attempts > 1` in `run_metadata.json`.

## Fable/Opus runs time out or feel slow

Claude Fable 5 turns can run noticeably longer than sonnet. Options:

- lower the effort: `--effort medium` (or `"effort": "medium"` in the config)
- pair with a fallback: `--fallback-model sonnet`
- cap spend per call: `"max_budget_usd_per_call": 1.5`
- note: `--effort` is not supported by haiku (the CLI errors if combined)

## All personas sound too similar

Use the agent-separated path and keep adherence checks enabled:

```bash
python3 skills/persona/scripts/simulate_survey.py \
  --config demo/running-shoes/concept-test/config.json \
  --analyze --report-llm
```

If you bypass the orchestrator or reuse malformed persona files, responses can
collapse toward the same tone.

## Demo commands fail with `file not found`

The running shoes demo config path is:

- `demo/running-shoes/concept-test/config.json`

Older references to `demo/running-shoes/config.json` are stale.

## `report.md` is missing

For existing raw results, regenerate the report with:

```bash
python3 skills/persona/scripts/analyze_results.py \
  --input demo/running-shoes/concept-test/results/results.json \
  --survey-type concept-test \
  --report-only --topic "Running shoes"
```

If there is no `results.json`, you need to run the survey first.

## Tests fail against old demo paths

The bundled tests assume the per-mode demo layout. If you have local branches or
old fixtures, update them to read from `demo/running-shoes/concept-test/results/`
instead of `demo/running-shoes/results/`.

## Codex persona calls fail after working in an interactive session

Isolation runs `codex exec` with `--ignore-user-config`, so a model provider
or profile defined only in `~/.codex/config.toml` is not applied. If your
setup depends on it, turn isolation off for the run: `--no-isolation`, or
`"isolation": false` in the config. Your `AGENTS.md` and skills list are then
visible to persona calls.

## A Codex run reports no cost

Codex reports token counts but not cost or the serving model id, so
`total_cost_usd` and `actual_model_ids` are empty in `run_metadata.json`.
