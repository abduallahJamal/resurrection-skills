#!/bin/sh
# Install resurrection-skills into OpenCode / Claude Code / Codex / DeepSeek Harness.
# Examples:
#   ./install.sh --all --global
#   ./install.sh --all --project /path/to/your-project
set -eu
cd "$(dirname "$0")"

ARGS=""
for a in "$@"; do
  case "$a" in
    --global)  ARGS="$ARGS --scope global" ;;
    --project) ARGS="$ARGS --scope project" ;;
    *)         ARGS="$ARGS $a" ;;
  esac
done

# shellcheck disable=SC2086
exec python3 install.py $ARGS
