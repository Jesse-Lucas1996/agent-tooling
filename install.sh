#!/usr/bin/env bash
# Symlink every skill in ./skills that has a SKILL.md into ~/.claude/skills.
# Anything already there (that isn't already our symlink) is moved to ~/.claude/skills-backups/<name>-<timestamp>
# (outside the skills folder, so Claude doesn't load the backup as a second copy of the skill).
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
dest="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
mkdir -p "$dest"

for dir in "$repo"/skills/*/; do
  name="$(basename "$dir")"
  src="${dir%/}"
  if [[ ! -f "$src/SKILL.md" ]]; then
    echo "skip   $name (no SKILL.md yet)"
    continue
  fi
  target="$dest/$name"
  if [[ -L "$target" && "$(readlink -f "$target")" == "$(readlink -f "$src")" ]]; then
    echo "ok     $name"
    continue
  fi
  if [[ -e "$target" || -L "$target" ]]; then
    mkdir -p "${CLAUDE_SKILLS_BACKUP_DIR:-$HOME/.claude/skills-backups}"
    backup="${CLAUDE_SKILLS_BACKUP_DIR:-$HOME/.claude/skills-backups}/$name-$(date +%Y%m%d-%H%M%S)"
    mv "$target" "$backup"
    echo "backup $name -> $backup"
  fi
  ln -s "$src" "$target"
  echo "link   $name -> $src"
done
