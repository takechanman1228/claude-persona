# Troubleshooting

Start with `run_metadata.json` in the run's output directory. `failure_stage`
says where the run stopped: `preflight` (the model CLI could not be reached),
`simulation` (a persona call failed), or `validation` (a response could not
be parsed). `preflight.error` and `per_persona[].error` carry the detail.

`<skill-dir>` is the directory that contains `SKILL.md`.

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| `failure_stage: "preflight"` | The `claude` or `codex` CLI is missing, not signed in, or offline | Check the CLI is on PATH and signed in by running it once interactively; check the network |
| A persona call hangs, then times out | CLI not signed in, or rate-limited | Sign in; lower `--concurrency`; retry later |
| `Credit balance is too low` on the Claude CLI while the subscription is fine | `ANTHROPIC_API_KEY` is exported, so calls bill the API key instead of the subscription | Run with `env -u ANTHROPIC_API_KEY python3 <skill-dir>/scripts/simulate_survey.py ...` |
| Every persona gives much the same answer | The panel was simulated in one shared context, or the personas are near-duplicates | Run through `simulate_survey.py`; check `validate_panel.py` for Big Five near-duplicates |
| `validate_response` failures and retries | The model returned the wrong JSON shape | The engine retries up to three times; if it persists, check that the config's `survey_type` matches the template keys |
| Concept test rejects a persona's choice | Options in `variables.concepts` do not start with `A:`, `B:`, ... on their own lines | Reformat the options as `**A: Name** — description` |
| `ModuleNotFoundError: pandas` (or matplotlib, seaborn) | Analysis dependencies are not installed | `python3 -m pip install -r <skill-dir>/requirements.txt` (analysis only; the simulation itself has no dependencies) |
| `report.md` has no charts | `--report-only` was used, or matplotlib is missing | Re-run the analysis without `--report-only`; install matplotlib |
| `Panel directory not found` | `panel_dir` is relative to the working directory, and the script ran from somewhere else | Run from the directory that contains `personas/`, or use an absolute `panel_dir` |
| Panel validation `fail` | Count mismatch, duplicate names, missing manifest fields | Run `validate_panel.py --panel-dir <dir>` without `--json` to read the report; fix those personas and re-validate |
| Panel validation `warning` | Repeated occupations or surnames, age clustering, similar Big Five profiles | Does not block; regenerate the specific personas if the panel needs to be sharper |
| The panel lacks diversity | Too few personas, or the topic is very narrow | Add personas; broaden the topic; revisit the diversity dimensions |
| A CLI flag is rejected as unknown | A wrapper or old CLI version | The engine only emits `--json-schema` and `--safe-mode` when the installed `claude` advertises them; pass `--no-structured-output` or `--no-isolation` to force them off |
