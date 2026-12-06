#!/usr/bin/env bash
# Copies the self-contained `persona` skill into an agent's user skills folder.
#
#   bash install.sh            # Claude Code  (~/.claude/skills/persona)
#   bash install.sh --codex    # Codex        (~/.agents/skills/persona)
#   bash install.sh --all      # both
#
# Piped:  curl -fsSL .../install.sh | bash -s -- --codex
set -euo pipefail

main() {
    VERSION="0.3.1"
    # PERSONA_SKILLS_REPO overrides the download source (used by CI to test
    # the piped install against the checkout instead of the published repo).
    REPO_URL="${PERSONA_SKILLS_REPO:-https://github.com/takechanman1228/claude-persona}"
    CLAUDE_DIR="${HOME}/.claude/skills/persona"
    CODEX_DIR="${HOME}/.agents/skills/persona"
    # Set only when this file is run from disk. Piped through `curl | bash`
    # there is no script file, and the current directory must not be mistaken
    # for a local checkout.
    SCRIPT_DIR=""
    if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
        SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    fi

    local targets=()
    case "${1:-}" in
        ""|--claude) targets=("${CLAUDE_DIR}") ;;
        --codex)     targets=("${CODEX_DIR}") ;;
        --all)       targets=("${CLAUDE_DIR}" "${CODEX_DIR}") ;;
        *)
            echo "Usage: install.sh [--claude | --codex | --all]" >&2
            exit 2
            ;;
    esac

    echo "persona-skills ${VERSION} installer"
    echo ""

    command -v python3 >/dev/null 2>&1 || {
        echo "Error: python3 is required but not installed." >&2
        exit 1
    }
    python3 -c "import sys; assert sys.version_info >= (3, 10)" 2>/dev/null || {
        echo "Error: Python 3.10+ is required. Found: $(python3 --version)" >&2
        exit 1
    }

    if [ -n "${SCRIPT_DIR}" ] && [ -f "${SCRIPT_DIR}/skills/persona/SKILL.md" ]; then
        SRC="${SCRIPT_DIR}/skills/persona"
        echo "[ok] Installing from local source"
    else
        command -v git >/dev/null 2>&1 || {
            echo "Error: git is required to download the skill." >&2
            exit 1
        }
        TEMP_DIR="$(mktemp -d)"
        trap 'rm -rf "${TEMP_DIR}"' EXIT
        echo "[..] Downloading ${REPO_URL}"
        if ! git clone --quiet --depth 1 "${REPO_URL}" "${TEMP_DIR}/repo"; then
            echo "Error: could not download ${REPO_URL}" >&2
            exit 1
        fi
        SRC="${TEMP_DIR}/repo/skills/persona"
        echo "[ok] Downloaded repository"
    fi

    for target in "${targets[@]}"; do
        echo "[..] Installing into ${target}"
        rm -rf "${target}"
        mkdir -p "$(dirname "${target}")"
        cp -R "${SRC}" "${target}"
        find "${target}" -name '__pycache__' -type d -prune -exec rm -rf {} +
        echo "[ok] Installed"
    done

    local requirements="${targets[0]}/requirements.txt"
    echo "[..] Installing Python dependencies for analysis (best effort)"
    if python3 -m pip install --user -r "${requirements}" >/dev/null 2>&1; then
        echo "[ok] Python dependencies installed"
    else
        echo "[warn] Could not install Python dependencies automatically."
        echo "       Run manually:"
        echo "       python3 -m pip install --user -r ${requirements}"
    fi

    echo ""
    echo "[ok] persona-skills ${VERSION} installed"
    echo ""
    echo "Next: restart your agent, then ask it something like"
    echo "  \"Build a panel of running shoe shoppers and test these three concepts\""
    echo "or call the skill directly: /persona (Claude Code) or \$persona (Codex)."
}

main "$@"
