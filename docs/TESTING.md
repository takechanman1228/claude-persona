# Testing

## 0. Deterministic Smoke Checks

Run these from the repository root on normal code changes. CI
(`.github/workflows/ci.yml`) runs the unit tests on every pull request, on
Linux, macOS, and Windows, together with the installers, a few static checks,
and `claude plugin validate`. None of it calls a model.

`tests/test_end_to_end.py` starts the engine as a real process with `claude`
and `codex` replaced by `tests/support/fake_cli.py`. It checks what a full
run promises (one isolated, tool-less call per persona; results, metadata,
and report written; a bad answer retried) but says nothing about what a real
model answers. For that, use the release gate in section 4.

### Unit tests

```bash
python3 -m unittest discover -s tests -v
```

### Syntax / import smoke

```bash
python3 -m py_compile skills/persona/scripts/*.py
```

### Analyze-only smoke on a temp copy

This avoids overwriting tracked demo outputs while still testing the analysis path.

```bash
tmpdir="$(mktemp -d)"
cp demo/running-shoes/concept-test/results/results.json "$tmpdir/results.json"
python3 skills/persona/scripts/analyze_results.py \
  --input "$tmpdir/results.json" \
  --survey-type concept-test \
  --report-only
```

### Large-change dry run

Use this after prompt, config, or orchestration edits.

```bash
python3 skills/persona/scripts/simulate_survey.py \
  --config demo/running-shoes/concept-test/config.json \
  --dry-run
```

### Ask dry run

```bash
python3 skills/persona/scripts/simulate_survey.py \
  --config configs/running-shoes-ask-demo.json \
  --dry-run
```

## 1. Triggering Tests

Trigger cases live in `evals/`, one directory per case. `trigger-*` cases are
requests that should load the skill; `no-trigger-*` cases are near misses
that should not. Each case has one grader that checks whether the `persona`
skill was invoked. Run them with Claude Code 2.1.269 or later:

```bash
claude plugin eval . --runs 1 --ablation none
```

Each run is a real model session and counts against usage: the nine cases
cost about a dollar at one run each. Run them before a release or after
changing the skill's `description`, not on every change. To run a subset,
filter by tag or name: `--tag trigger`, `--case 'trigger-ja-*'`.

Triggering is probabilistic, so judge a case on two or three runs
(`--runs 3`) before concluding that a description change helped or hurt.

When adding a case:

- Write a realistic request, not a keyword. A request that never says
  "persona" or "concept test" is the one worth testing.
- Make it a request to do the work, with the inputs included. A prompt that
  says "don't run anything yet" or "I'll paste the options next" lets the
  agent answer from the description alone without loading the skill, which
  fails the case for a reason unrelated to the description.
- Keep the `append_system_prompt` note and the `allowed_tools` list from the
  existing cases. Without them a triggered run goes on to generate a panel
  and costs several times more.

## 2. Functional Tests

### Ask (end-to-end)

```
Test: /persona ask What frustrates you most about buying running shoes online?
Given: demo/running-shoes/personas panel exists (15 topic-only personas)
When: Skill completes ask workflow
Then:
  - Panel auto-detected (no --panel flag needed)
  - simulate_survey.py runs with survey_type=ask
  - results.json has N entries, each with short_answer and reasoning in responses
  - summary.json has top_signals, emotion_distribution
  - report.md includes Direct Answer, Where They Agreed / Differed, Notable Verbatims
  - No preflight or validation failures
```

### Ask (dry-run, no API call)

```bash
python3 skills/persona/scripts/simulate_survey.py \
  --config configs/running-shoes-ask-demo.json \
  --dry-run
```

Success: Prints first persona's prompt containing the user_question. Exits 0.

### Concept test (end-to-end)

```
Test: /persona concept-test Evaluate 3 new canned coffee concepts
Given: 3 concept descriptions provided interactively
When: Skill completes full workflow
Then:
  - 5 personas generated with unique archetype labels
  - manifest.json created in personas/{survey-id}/
  - simulate_survey.py runs with the host agent's backend
  - results.json has 5 entries with valid responses
  - report.md generated with Preference Verdict, Key Findings, Verbatims
  - No preflight or validation failures
```

### Message A/B test

```
Test: /persona concept-test Compare 2 ad headlines for our new energy drink
Given: 2 headline options provided
When: Skill completes full workflow
Then:
  - 5 personas generated with relevant diversity for energy drink consumers
  - results.json has 5 entries with preferred_option and reasoning
  - report.md identifies which headline resonates and with which personas
```

## 3. Performance Comparison

### Without skill
- User provides instructions each time
- 10-15 back-and-forth messages to set up personas + survey
- Inconsistent output format across sessions

### With skill
- Automatic workflow execution from single command
- 2-3 clarifying questions only (missing concept details)
- Consistent results.json + report.md format every time
- Reproducible persona generation via manifest.json

## 4. Release Gate Controlled E2E

Do not run this on every small change. Use it before release or after major workflow changes.

```bash
python3 skills/persona/scripts/simulate_survey.py \
  --config demo/running-shoes/concept-test/config.json \
  --analyze --report-llm
```

Success criteria:

- backend preflight succeeds
- `failure_stage` remains `null`
- `results.json`, `run_metadata.json`, `summary.json`, and `report.md` are generated
- no unexpected `validation_issues` remain in `per_persona`
