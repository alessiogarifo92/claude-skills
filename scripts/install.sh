#!/usr/bin/env bash
# Link this repo's skills, agents and global CLAUDE.md into ~/.claude (idempotent, never overwrites real files).
# Usage: scripts/install.sh [--dry-run]
set -euo pipefail
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="${CLAUDE_HOME:-$HOME/.claude}"
dry=0; [ "${1:-}" = "--dry-run" ] && dry=1
say() { [ $dry -eq 1 ] || echo "$@"; }
run() { if [ $dry -eq 1 ]; then echo "would: $*"; else "$@"; fi; }
link() { # link <src> <dst>
  if [ -L "$2" ]; then [ "$(readlink "$2")" = "$1" ] && return 0; run ln -sfn "$1" "$2"; say "relinked $2"
  elif [ -e "$2" ]; then echo "SKIP $2 exists and is not a symlink (move it aside to link)"
  else run ln -s "$1" "$2"; say "linked $2"; fi
}
run mkdir -p "$dest/skills" "$dest/agents" "$dest/hooks"
for d in "$repo"/*/SKILL.md; do n="$(basename "$(dirname "$d")")"; link "$repo/$n" "$dest/skills/$n"; done
for a in "$repo"/agents/*.md; do link "$a" "$dest/agents/$(basename "$a")"; done
link "$repo/CLAUDE.md" "$dest/CLAUDE.md"
link "$repo/scripts/agent-guard.sh" "$dest/hooks/agent-guard.sh"   # agents' PreToolUse hook: no git/GitHub writes
link "$repo/scripts/careful-guard.sh" "$dest/hooks/careful-guard.sh"   # main session's PreToolUse hook: destructive commands ask
link "$repo/scripts/model-guard.sh" "$dest/hooks/model-guard.sh"   # main session's PreToolUse hook: code-writing child sessions on opus
link "$repo/scripts/prompt-router.sh" "$dest/hooks/prompt-router.sh"   # UserPromptSubmit hook: new project / UI work -> project-lifecycle
link "$repo/scripts/session-budget.sh" "$dest/hooks/session-budget.sh"   # long sessions: tell the user to replace them
echo "Done. settings.json is not touched (merge $repo/settings.json by hand if wanted)."
