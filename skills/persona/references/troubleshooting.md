# Troubleshooting

Start with the script's error output and `run_metadata.json` in the run's
output directory. `failure_stage` is `preflight` when the model CLI could not
be reached (`preflight.error` has the detail) and `insufficient_responses`
when fewer than half the personas returned a valid answer. It stays `null`
otherwise, including when every persona failed, so also read
`per_persona[].error` and `per_persona[].validation_issues`.

If there is no `run_metadata.json` at all, the run stopped before it started:
neither CLI is on PATH, or the config or panel could not be read. The error
output says which.

To redo only the analysis and report on answers that are already saved:

```bash
python3 <skill-dir>/scripts/analyze_results.py --input <run-dir>/results.json --survey-type <ask|concept-test>
```

That writes the CSV, summary, charts, and a rule-based template report
without calling a model. A normal ask or concept-test run has a model-written
report instead; to get that back, add `--report-llm --backend <backend>`,
with the `backend` recorded in `run_metadata.json`, and `--model <model>` if
the run's config set `model` or `report_model`. Leave `--report-llm` off if
the run used `--no-report-llm`.

`<skill-dir>` is the directory that contains `SKILL.md`.

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| `failure_stage: "preflight"` | The `claude` or `codex` CLI is not signed in, or offline | Sign in by running the CLI once interactively; check the network |
| `Neither claude nor codex CLI is available on PATH`, no `run_metadata.json` | Neither CLI is installed | The engine needs one of them; install and sign in, or offer the labeled in-conversation fallback |
| Preflight fails with `Operation not permitted`, or `failed to initialize in-process app-server client` | The host agent runs commands in a sandbox, and the model CLI cannot start or reach the network from inside it. Codex does this by default | Re-run the command with permission to leave the sandbox (in Codex, approve the escalation, or start it with full access). Switching `--backend` works only if the other CLI is installed, and changes which model answers: tell the user |
| `failure_stage: "insufficient_responses"` | Fewer than half the personas returned a valid answer | Read `per_persona[].error`; usually rate limits (lower `--concurrency`) or sign-in |
| A persona call hangs, then times out | CLI not signed in, or rate-limited | Sign in; lower `--concurrency`; retry later |
| `Credit balance is too low` on the Claude CLI while the subscription is fine | `ANTHROPIC_API_KEY` is exported, so calls bill the API key instead of the subscription | Run with `env -u ANTHROPIC_API_KEY python3 <skill-dir>/scripts/simulate_survey.py ...` |
| Every persona gives much the same answer | The panel was simulated in one shared context, or the personas are near-duplicates | Run through `simulate_survey.py`; check `validate_panel.py` for Big Five near-duplicates |
| `validate_response` failures and retries | The model returned the wrong JSON shape | The engine retries up to three times; if it persists, check that the config's `survey_type` matches the template keys |
| Concept test rejects a persona's choice | Options in `variables.concepts` do not start with `A:`, `B:`, ... on their own lines | Reformat the options as `**A: Name** — description` |
| `ModuleNotFoundError: pandas` (or matplotlib, seaborn) | Analysis dependencies are not installed | `python3 -m pip install -r <skill-dir>/requirements.txt`, then re-run only the analysis as shown above. The persona answers are already in `results.json`; do not re-run the simulation |
| `report.md` has no charts | `--report-only` was used, or matplotlib is missing | Re-run the analysis without `--report-only`; install matplotlib |
| `Panel directory not found` | `panel_dir` is relative to the working directory, and the script ran from somewhere else | Run from the directory that contains `personas/`, or use an absolute `panel_dir` |
| Panel validation `fail` | Count mismatch, duplicate names, missing manifest fields | Run `validate_panel.py --panel-dir <dir>` without `--json` to read the report; fix those personas and re-validate |
| Panel validation `warning` | Repeated occupations or surnames, age clustering, similar Big Five profiles | Does not block; regenerate the specific personas if the panel needs to be sharper |
| The panel lacks diversity | Too few personas, or the topic is very narrow | Add personas; broaden the topic; revisit the diversity dimensions |
| A CLI flag is rejected as unknown | A wrapper or old CLI version | The engine only emits `--json-schema` and `--safe-mode` when the installed `claude` advertises them; pass `--no-structured-output` or `--no-isolation` to force them off |
