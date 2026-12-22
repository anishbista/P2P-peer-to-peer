#!/usr/bin/env bash
# PostToolUse hook: format the file Claude just edited.
f=$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))')
case "$f" in
  *.py)   if command -v ruff >/dev/null; then ruff format -q "$f"; else uvx -q ruff format -q "$f"; fi ;;
  *.dart) dart format "$f" >/dev/null ;;
esac
exit 0
