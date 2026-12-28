#!/usr/bin/env bash
# Install all opencode-lab-kit skills into ~/.config/opencode/skills
set -euo pipefail

REPO_SKILLS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills"
TARGET_ROOT="${HOME}/.config/opencode/skills"
FORCE=0
[[ "${1:-}" == "--force" ]] && FORCE=1

mkdir -p "$TARGET_ROOT"
installed=0
for src in "$REPO_SKILLS"/*; do
  [[ -f "$src/SKILL.md" ]] || continue
  name="$(basename "$src")"
  dst="$TARGET_ROOT/$name"
  if [[ -e "$dst" && "$FORCE" -eq 0 ]]; then
    echo "SKIP: $name already installed (use --force to update)"
    continue
  fi
  rm -rf "$dst"
  cp -R "$src" "$dst"
  find "$dst" -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
  echo "INSTALLED: $name -> $dst"
  installed=$((installed + 1))
done

echo "Done ($installed installed). In OpenCode run /reload."
