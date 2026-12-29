#!/bin/bash
# HC-016: The estimate reminder
# Claude Code hook on UserPromptSubmit and on PostToolUse Write|Edit
# (project-os-dev TASK-0245). The contract is in tools/instructions/HOOKS.md.
#
# When a background helper finishes, or the main session sets a task note to
# done, it asks the model to revise its open estimate or to say that it still
# holds. This script only decides whether one of those two things happened.
# tools/scripts/estimate.py reads the saved estimate, decides whether to speak
# and words the sentence, so the file has one reader. Python starts only after
# one of the two things happened in a session that has an estimate file.
#
# It fails open: anything unexpected exits 0 with no output.
#
# PROJECT_OS_ESTIMATE_REMINDER=0 (or any value that is not a positive number)
# turns it off.

INPUT="$(cat 2>/dev/null)" || exit 0

ON="${PROJECT_OS_ESTIMATE_REMINDER:-1}"
[[ "$ON" =~ ^[0-9]+$ ]] && [ "$((10#$ON))" -gt 0 ] || exit 0

# A sub-agent's own call carries agent_id; the main session's never does.
case "$INPUT" in
  *'"agent_id"'*) exit 0 ;;
esac

ws='[[:space:]]*'
case "$INPUT" in
  *'<task-notification>'*)
    # A finished helper reaches the main session as a prompt that starts with
    # this tag. A prompt of the person's that only quotes it does not.
    re_note="\"prompt\"$ws:$ws\"<task-notification>"
    if [[ "$INPUT" =~ $re_note ]]; then
      # A helper is a sub-agent or a workflow, as for HC-006. A background
      # shell command and a monitor's event send the same tag.
      SUMMARY="${INPUT#*<summary>}"
      case "$SUMMARY" in
        'Agent \"'* | 'Dynamic workflow \"'*) EVENT=UserPromptSubmit; PART=helper ;;
        *) exit 0 ;;
      esac
    fi
    ;;
esac

if [ -z "${PART:-}" ]; then
  # A task note set to done. Claude Code reports the patch an edit made: it
  # adds the line "status: done" and does not also remove it. A call made from
  # a Code Mode script may report no patch, so an Edit is then judged by its
  # two texts: the new one holds that line and the old one does not.
  case "$INPUT" in
    *TASK-*status:* | *status:*TASK-*) ;;
    *) exit 0 ;;
  esac
  re_tool="\"tool_name\"$ws:$ws\"(Write|Edit)\""
  [[ "$INPUT" =~ $re_tool ]] || exit 0
  re_file="\"file_path\"$ws:$ws\"[^\"]*/TASK-[0-9]+[^\"/]*\\.md\""
  [[ "$INPUT" =~ $re_file ]] || exit 0
  done_text='status:[[:space:]]*(done|\\"done\\"|'"'done'"')[[:space:]]*(#[^"\\]*)?(\\r)?'
  re_patch="\"structuredPatch\"$ws:$ws\\[$ws\\{"
  if [[ "$INPUT" =~ $re_patch ]]; then
    re_added="\"\\+${done_text}\""
    re_removed="\"-${done_text}\""
    [[ "$INPUT" =~ $re_added ]] || exit 0
    [[ "$INPUT" =~ $re_removed ]] && exit 0
  else
    value="$ws:$ws\"((\\\\.|[^\"\\\\])*)\""
    re_old="\"old_string\"$value"
    re_new="\"new_string\"$value"
    re_line="(^|\\\\n)${done_text}(\\\\n|\$)"
    [[ "$INPUT" =~ $re_new ]] || exit 0
    [[ "${BASH_REMATCH[1]}" =~ $re_line ]] || exit 0
    [[ "$INPUT" =~ $re_old ]] || exit 0
    [[ "${BASH_REMATCH[1]}" =~ $re_line ]] && exit 0
  fi
  EVENT=PostToolUse
  PART=task
fi

re_session="\"session_id\"$ws:$ws\"([^\"]+)\""
[[ "$INPUT" =~ $re_session ]] || exit 0
SESSION="${BASH_REMATCH[1]}"

ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
SAFE="${SESSION//[^A-Za-z0-9_.-]/_}"
[ -f "$ROOT/.project-os/estimates/${SAFE:0:120}.json" ] || exit 0
SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd)/../../../scripts/estimate.py"
[ -f "$SCRIPT" ] || exit 0

TEXT="$(python3 "$SCRIPT" --repo-root "$ROOT" --session "$SESSION" --remind "$PART" 2>/dev/null)" || exit 0
# The sentence holds clock times and fixed words; anything that would break the
# JSON means something else was printed.
case "$TEXT" in
  '' | *'"'* | *\\* | *$'\n'*) exit 0 ;;
esac
printf '{"hookSpecificOutput": {"hookEventName": "%s", "additionalContext": "project-os: %s"}}\n' "$EVENT" "$TEXT"
exit 0
