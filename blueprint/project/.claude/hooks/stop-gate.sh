#!/usr/bin/env bash
# Stop hook: Claude may stop only when the check passes.
# Exit 2 sends the output back to Claude and keeps it working; exit 1 would only show a warning.
# In settings.json:  "command": "bash \"$CLAUDE_PROJECT_DIR/.claude/hooks/stop-gate.sh\" 'pytest -q tests/unit'"
CHECK="${1:?usage: stop-gate.sh '<check command>'}"
INPUT="$(cat)"
# second visit in a row: let Claude stop and report, instead of looping on a check it cannot fix
if printf '%s' "$INPUT" | grep -Eq '"stop_hook_active"[[:space:]]*:[[:space:]]*true'; then exit 0; fi
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
LIMIT=()
if command -v timeout > /dev/null; then LIMIT=(timeout "${STOP_GATE_TIMEOUT:-300}"); fi # macOS has no timeout command
OUT="$(${LIMIT[@]+"${LIMIT[@]}"} bash -c "$CHECK" 2>&1)"
RC=$?
[ "$RC" -eq 0 ] && exit 0
{
  echo "Not finished: the check '$CHECK' exited $RC. Fix the cause (do not weaken the check), then stop."
  printf '%s\n' "$OUT" | tail -n 40
} >&2
exit 2
