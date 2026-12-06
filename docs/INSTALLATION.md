# Installation

The `persona` skill follows the open [Agent Skills](https://agentskills.io)
format and is self-contained in `skills/persona/`. It runs under Claude Code
and Codex; other agents that read Agent Skills can load it, but persona calls
need the `claude` or `codex` CLI.

## Prerequisites

| Requirement | Version | Purpose |
|-------------|---------|---------|
| Claude Code or Codex CLI | Claude Code 2.1.173+ or Codex CLI 0.173+ tested; older versions run with fewer isolation guarantees | Runs the skill and the per-persona calls |
| Python | 3.10+ | Simulation and analysis scripts |
| pandas, matplotlib, seaborn | see `skills/persona/requirements.txt` | Analysis, charts, CSV export |

The simulation itself has no Python dependencies. Install the analysis ones
with:

```bash
python3 -m pip install --user pandas matplotlib seaborn
```

## Claude Code

```
/plugin marketplace add takechanman1228/claude-persona
/plugin install persona-skills@claude-persona
```

Restart Claude Code. The skill loads on its own when you ask a matching
question, or call it directly as `/persona-skills:persona`.

Upgrading from the plugin's former name, `claude-persona`: update the
marketplace (`/plugin marketplace update claude-persona`) and restart Claude
Code, which migrates the install to `persona-skills`. The old plugin has to
be enabled for this; a disabled one is left alone, and
`claude plugin update claude-persona@claude-persona` reports "not found"
because the name no longer exists. If Claude Code reports that the plugin is
not cached, run `/reload-plugins`.

## Codex

```bash
codex plugin marketplace add takechanman1228/claude-persona
codex plugin add persona-skills@claude-persona
```

Start a new Codex session. The skill loads on its own when you ask a matching
question, or call it directly as `$persona`.

## Any agent, with a skills installer

```bash
# skills CLI: pick the agent with -a (claude-code, codex, cursor, ...)
npx skills add takechanman1228/claude-persona -a codex

# GitHub CLI 2.90+
gh skill install takechanman1228/claude-persona persona --agent codex --scope user

# Antigravity (Gemini): installs to ~/.gemini/config/skills/persona
npx skills add takechanman1228/claude-persona -g -a antigravity -s persona
```

Under Antigravity the skill loads from a plain request the same way, and the
persona calls still go to the `claude` or `codex` CLI.

To update the Antigravity copy later, run the same `add` command again. With
skills CLI 1.10.1, `npx skills update` left it on the old version and put the
new one in `~/.agents/skills` instead, with a link from `~/.claude/skills`,
which shows up as a second copy of the skill in Codex and Claude Code. If that
happened, `npx skills remove persona -g` clears it.

## Install script

Copies `skills/persona/` into your user skills folder and installs the
analysis dependencies.

```bash
# Claude Code (~/.claude/skills/persona)
curl -fsSL https://raw.githubusercontent.com/takechanman1228/claude-persona/main/install.sh | bash

# Codex (~/.agents/skills/persona)
curl -fsSL https://raw.githubusercontent.com/takechanman1228/claude-persona/main/install.sh | bash -s -- --codex
```

From a clone: `bash install.sh`, `bash install.sh --codex`, or
`bash install.sh --all`. On Windows use `install.ps1` (`-Codex`, `-All`).
Installed this way, the skill is called as `/persona` in Claude Code.

## Manual install

```bash
git clone https://github.com/takechanman1228/claude-persona.git
cp -R claude-persona/skills/persona ~/.claude/skills/persona    # Claude Code
cp -R claude-persona/skills/persona ~/.agents/skills/persona    # Codex
```

## Verify

Ask the agent "what skills are available?" and look for `persona`, or run the
engine's dry run from a clone:

```bash
python3 skills/persona/scripts/simulate_survey.py \
  --config demo/running-shoes/concept-test/config.json --dry-run
```

## Uninstall

- Plugin: `/plugin uninstall persona-skills@claude-persona` (Claude Code) or
  `codex plugin remove persona-skills@claude-persona` (Codex)
- Script or manual install: `bash uninstall.sh`, or delete the `persona`
  folder from the skills directory
