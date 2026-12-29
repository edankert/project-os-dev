#!/bin/bash
# HC-013: The hand-over reminder
# Claude Code PostToolUse hook, every tool (project-os-cockpit, Edwin 2026-11-20).
#
# Counts the main session's tool calls in the current user turn (a Code Mode
# script counts once, whatever it calls inside) and, at call N
# and again every 2N calls after it (N=15: calls 15, 45, 75), reminds the model
# that implementation, close-out and bulk reading go to the 'implementer',
# 'closer' and 'scout' subagents, run in the background. The rule is stated
# once, in tools/instructions/LIFECYCLE.md, "Execution"; a hook cannot measure
# its two minutes, so these 15 calls stand in for them. In the benchmark run
# that set the first hand-over rule, the session handed over only the
# close-out and kept the programming.
#
# It runs after every tool call of every session, so it is plain bash: no
# Python, no jq. It fails open: anything unexpected exits 0 with no output.
#
# When it speaks and the session has no open estimate, it also names
# tools/scripts/estimate.py (project-os-dev FEAT-0045).
#
# PROJECT_OS_HANDOVER_AFTER sets N (default 15); 0 or a non-number turns the
# reminder off. State: one small file per session in ${TMPDIR:-/tmp} holding
# the current prompt_id and its count; a new prompt_id starts again at 1.

INPUT="$(cat 2>/dev/null)" || exit 0

# A subagent's own call carries agent_id; the main session's never does. A
# rare false match (a tool input quoting the key) only loses a count.
case "$INPUT" in
  *'"agent_id"'*) exit 0 ;;
esac

ws='[[:space:]]*'
# In Code Mode the model sends one script (tool REPL) and the script makes the
# calls. Each of those reaches this hook with a tool_use_id starting "repl_".
# They are not counted: the script was one request to the model and is counted
# once, as REPL. Measured 2026-11-20: counting them, one script that read 130
# notes brought the reminder 14 times in 90 seconds.
re_inner="\"tool_use_id\"$ws:$ws\"repl_"
[[ "$INPUT" =~ $re_inner ]] && exit 0

# A hand-over is not counted: it is what the reminder asks for. Neither is
# Poll, which only waits for a script's output.
re_tool="\"tool_name\"$ws:$ws\"(Agent|Task|Poll)\""
[[ "$INPUT" =~ $re_tool ]] && exit 0

re_session="\"session_id\"$ws:$ws\"([^\"]+)\""
re_prompt="\"prompt_id\"$ws:$ws\"([^\"]+)\""
[[ "$INPUT" =~ $re_session ]] || exit 0
SESSION="${BASH_REMATCH[1]}"
[[ "$INPUT" =~ $re_prompt ]] || exit 0
PROMPT="${BASH_REMATCH[1]}"

AFTER="${PROJECT_OS_HANDOVER_AFTER:-15}"
[[ "$AFTER" =~ ^[0-9]+$ ]] || exit 0
AFTER=$((10#$AFTER))
[ "$AFTER" -gt 0 ] || exit 0

# The session id becomes a file name, so only safe characters survive.
SAFE="${SESSION//[^A-Za-z0-9_.-]/_}"
SAFE="${SAFE:0:120}"
PROMPT="${PROMPT//[^A-Za-z0-9_.-]/_}"
STATE="${TMPDIR:-/tmp}"
STATE="${STATE%/}/project-os-handover-$SAFE"

COUNT=0
if [ -f "$STATE" ]; then
  read -r SEEN SEEN_COUNT < "$STATE" 2>/dev/null
  if [ "$SEEN" = "$PROMPT" ] && [[ "$SEEN_COUNT" =~ ^[0-9]+$ ]]; then
    COUNT=$((10#$SEEN_COUNT))
  fi
fi
COUNT=$((COUNT + 1))
printf '%s %s\n' "$PROMPT" "$COUNT" > "$STATE" 2>/dev/null || exit 0

if [ "$COUNT" -eq "$AFTER" ] || { [ "$COUNT" -gt "$AFTER" ] && [ $(( (COUNT - AFTER) % (2 * AFTER) )) -eq 0 ]; }; then
  # A turn this long should have said when the person is needed again
  # (ESTIMATES.md). An estimate is open while its file holds "finished": null.
  # A second git worktree, where .git is a file under .git/worktrees/, has none.
  ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
  ESTIMATE="$ROOT/.project-os/estimates/$SAFE.json"
  SAVED=""
  [ -f "$ESTIMATE" ] && SAVED="$(< "$ESTIMATE")"
  GITFILE=""
  [ -f "$ROOT/.git" ] && GITFILE="$(< "$ROOT/.git")"
  re_open="\"finished\"$ws:$ws"'null'
  ASK=""
  if ! [[ "$SAVED" =~ $re_open ]] && [[ "$GITFILE" != *"/worktrees/"* ]]; then
    ASK=" No time is saved for when the user is needed again: tell them, and save it with 'python3 tools/scripts/estimate.py --minutes N --range LOW-HIGH' (tools/instructions/ESTIMATES.md)."
  fi
  printf '{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "%s"}}\n' \
    "project-os: this turn has made $COUNT tool calls in the main session. If what is left is implementation, close-out or bulk reading, hand it to 'implementer', 'closer' or 'scout' now, with the note's path: run it in the background and end your turn. Carry on here only if it is nearly finished or the next step needs your judgment.$ASK"
fi
exit 0
