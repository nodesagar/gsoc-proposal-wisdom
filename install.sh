#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODEX_HOME_DIR="${CODEX_HOME:-$HOME/.codex}"
SKILL_DST="$CODEX_HOME_DIR/skills/gsoc-proposal-wisdom"
BIN_DST="${LOCAL_BIN:-$HOME/.local/bin}"

mkdir -p "$CODEX_HOME_DIR/skills" "$BIN_DST"
mkdir -p "$SKILL_DST/references/generated/project_research"

rsync -a --exclude '__pycache__' --exclude '*.pyc' "$REPO_ROOT/skill/" "$SKILL_DST/"
install -m 755 "$REPO_ROOT/bin/gsoc-wisdom-refresh" "$BIN_DST/gsoc-wisdom-refresh"
install -m 755 "$REPO_ROOT/bin/gsoc-project-research" "$BIN_DST/gsoc-project-research"

cat <<EOF
Installed skill to:
  $SKILL_DST

Installed commands to:
  $BIN_DST/gsoc-wisdom-refresh
  $BIN_DST/gsoc-project-research

If "$BIN_DST" is not on your PATH, add:
  export PATH="$BIN_DST:\$PATH"
EOF
