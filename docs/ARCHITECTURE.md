# Architecture

`persona` is a hybrid skill: the host agent handles orchestration and
reporting, while Python owns the parts that must be repeatable: the
per-persona fan-out, validation, aggregation, and charts.

## Workflow

![Workflow](../assets/workflow.svg)

## Layout

The skill is self-contained in `skills/persona/`, so the same directory
installs as a Claude Code plugin, a Codex plugin, or a plain Agent Skill.

| File | Role |
|------|------|
| `skills/persona/SKILL.md` | what the agent reads: the three jobs, the rules that are not negotiable, and pointers to the references |
| `skills/persona/scripts/simulate_survey.py` | loads personas, builds prompts, runs one isolated call per persona, validates responses |
| `skills/persona/scripts/analyze_results.py` | normalizes responses, writes summaries, charts, CSVs, and reports |
| `skills/persona/scripts/validate_panel.py` | quality gate for a generated panel |
| `skills/persona/scripts/llm_backends.py` | backend abstraction for the `claude` and `codex` CLIs |
| `skills/persona/references/*.md` | prompts, schemas, report structures, options |
| `skills/persona/templates/*.md` | survey-type question flows |
| `skills/persona/agents/openai.yaml` | Codex display metadata for the skill |
| `.claude-plugin/` | Claude Code plugin and marketplace manifests |
| `plugin.json`, `.agents/plugins/marketplace.json` | portable plugin manifest and Codex marketplace |
| `evals/` | trigger evals for `claude plugin eval` |

## Differentiator

The core product claim is not just "AI personas." It is the execution model:

- one persona per process, so answers cannot anchor on each other
- context isolation per call: the user's own instructions, plugins, skills,
  and project files never enter persona context
  (`claude --safe-mode --tools ""`; on Codex, `--ignore-user-config`, no
  AGENTS.md or skills list, an empty working directory, and no tools)
- schema-constrained output with text-extraction fallback, plus per-response
  validation and retries
- optional adherence scoring across four axes
- deterministic summary artifacts alongside the narrative report, with token
  usage in `run_metadata.json` (and cost and exact model ids on Claude)

Newer CLI flags are capability-detected at runtime (`claude --help` and
`codex exec --help` are probed once per process), so the engine runs on older
CLI versions with fewer guarantees.

## Why the skill text is short

`SKILL.md` states the goal, the three jobs, and the four things that must not
be improvised, with the reason for each. Everything a capable model can work
out (parsing a request, laying out a table, wording a summary) is left to it.
What must be exact lives in code or in the reference files.
