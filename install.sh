#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-all}"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills/staj-tara"

install_to() {
  mkdir -p "$(dirname "$1")"
  rm -rf "$1"
  cp -R "$SRC" "$1"
  echo "Kuruldu: $1"
}

CLAUDE="$HOME/.claude/skills/staj-tara"
CODEX="$HOME/.agents/skills/staj-tara"
ANTIGRAVITY="$HOME/.gemini/config/skills/staj-tara"

case "$TARGET" in
  all)         install_to "$CLAUDE"; install_to "$CODEX"; install_to "$ANTIGRAVITY" ;;
  claude)      install_to "$CLAUDE" ;;
  codex)       install_to "$CODEX" ;;
  antigravity) install_to "$ANTIGRAVITY" ;;
  *) echo "Kullanim: ./install.sh [all|claude|codex|antigravity]"; exit 1 ;;
esac

echo "Ajanini yeniden baslat ve 'staj kur' yaz."
