#!/bin/bash
# HC-015: The main session's own code edits
# Claude Code PreToolUse hook for Write/Edit (project-os-dev FEAT-0046).
#
# The main session stays free to talk and hands long work to a background
# helper (tools/instructions/LIFECYCLE.md, "Execution"). A hook cannot measure
# time, so this one counts the main session's edit calls to code files in one
# user turn and warns, once, at the first one that stops the edit being small:
# call N+1 (N=3), or a call holding more than 80 lines, old and new text
# together. It never refuses an edit: it returns additionalContext and no
# permissionDecision.
#
# PROJECT_OS_MAIN_EDITS sets N (default 3); 0 or a non-number turns the whole
# warning off. State: one small file per session in ${TMPDIR:-/tmp} holding the
# current prompt_id, its count and whether it has warned.
#
# It fails open: anything unexpected exits 0 with no output. No Python.

# Read the input before anything can exit, so the writer never gets a broken
# pipe.
INPUT="$(cat 2>/dev/null)" || exit 0

SMALL="${PROJECT_OS_MAIN_EDITS:-3}"
[[ "$SMALL" =~ ^[0-9]+$ ]] || exit 0
SMALL=$((10#$SMALL))
[ "$SMALL" -gt 0 ] || exit 0
MAX_LINES=80

# A subagent's own call carries agent_id; the main session's never does. Text
# that quotes the key is escaped inside the JSON and does not match.
case "$INPUT" in
  *'"agent_id"'*) exit 0 ;;
esac

# One jq run gives the three fields and the number of lines in the edit's text.
# jq counts them so that a source file holding a literal "\n" is not counted
# twice; it takes a few tens of milliseconds on a 1 MB Write.
FIELDS="$(printf '%s' "$INPUT" | jq -r '
  def lines: if type != "string" or . == "" then 0
             else (split("\n") | length) - (if endswith("\n") then 1 else 0 end) end;
  .session_id // "", .prompt_id // "",
  ([.tool_input.content, .tool_input.old_string, .tool_input.new_string] | map(lines) | add),
  .tool_input.file_path // ""' 2>/dev/null)"
{ read -r SESSION; read -r PROMPT; read -r LINES_HELD; IFS= read -r FILE_PATH; } <<< "$FIELDS"
[ -n "$SESSION" ] && [ -n "$PROMPT" ] && [ -n "$FILE_PATH" ] || exit 0

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -r "$SCRIPT_DIR/shared/code-path.sh" ] || exit 0
. "$SCRIPT_DIR/shared/code-path.sh"
code_file_repo "$FILE_PATH" || exit 0

# The session id becomes a file name, so only safe characters survive.
SAFE="${SESSION//[^A-Za-z0-9_.-]/_}"
SAFE="${SAFE:0:120}"
PROMPT="${PROMPT//[^A-Za-z0-9_.-]/_}"
STATE="${TMPDIR:-/tmp}"
STATE="${STATE%/}/project-os-main-edits-$SAFE"

COUNT=0
WARNED=0
if [ -f "$STATE" ]; then
  read -r SEEN SEEN_COUNT SEEN_WARNED < "$STATE" 2>/dev/null
  if [ "$SEEN" = "$PROMPT" ] && [[ "$SEEN_COUNT" =~ ^[0-9]+$ ]]; then
    COUNT=$((10#$SEEN_COUNT))
    [ "$SEEN_WARNED" = "1" ] && WARNED=1
  fi
fi
COUNT=$((COUNT + 1))

SPEAK=0
if [ "$WARNED" -eq 0 ] && { [ "$COUNT" -gt "$SMALL" ] || [ "$LINES_HELD" -gt "$MAX_LINES" ]; }; then
  SPEAK=1
  WARNED=1
fi
# Unsaved state would repeat the warning on every edit, so say nothing then.
{ printf '%s %s %s\n' "$PROMPT" "$COUNT" "$WARNED" > "$STATE"; } 2>/dev/null || exit 0

if [ "$SPEAK" -eq 1 ]; then
  printf '{"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "%s"}}\n' \
    "project-os: code edits by the main session in this turn: $COUNT. That is no longer a small edit. Hand the rest to a background 'implementer' with the task note's path, then end your turn, so the user can talk to you (tools/instructions/LIFECYCLE.md, Execution). Carry on here only if the change is nearly finished."
fi
exit 0
