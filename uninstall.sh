#!/usr/bin/env bash
# Removes the `persona` skill installed by install.sh.
set -euo pipefail

TARGETS=("${HOME}/.claude/skills/persona" "${HOME}/.agents/skills/persona")

found=()
for target in "${TARGETS[@]}"; do
    [ -d "${target}" ] && found+=("${target}")
done

if [ "${#found[@]}" -eq 0 ]; then
    echo "The persona skill is not installed in ~/.claude/skills or ~/.agents/skills."
    exit 0
fi

echo "This will remove:"
printf '  %s\n' "${found[@]}"
read -rp "Continue? [y/N] " confirm

if [[ ! "${confirm}" =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 0
fi

for target in "${found[@]}"; do
    rm -rf "${target}"
done
echo "[ok] Removed. Restart your agent to complete removal."
