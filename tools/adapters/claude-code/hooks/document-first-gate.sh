#!/bin/bash
# HC-001: Document-First Gate
# Claude Code PreToolUse hook for Write/Edit tools
#
# Checks that focus.task or focus.issue is set in SNAPSHOT.yaml
# before allowing code file edits (the exempt paths are listed once in
# tools/instructions/HOOKS.md HC-001).
#
# Exit 0 = allow (no output or empty output)
# To block: exit 0 with JSON containing permissionDecision: "deny"

# Read the tool input (passed via stdin as JSON)
INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty' 2>/dev/null)
if [ -z "$FILE_PATH" ]; then
  # Fallback for non-jq environments
  FILE_PATH=$(echo "$INPUT" | grep -o '"file_path"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*"file_path"[[:space:]]*:[[:space:]]*"//' | sed 's/"$//')
fi

# If no file path found, allow (not a file operation)
if [ -z "$FILE_PATH" ]; then
  exit 0
fi

# Only a code file in a project-os repo is gated. The exempt paths and the
# search for the file's repo are in shared/code-path.sh. Without that file the
# gate cannot tell, and allows.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -r "$SCRIPT_DIR/shared/code-path.sh" ] || exit 0
. "$SCRIPT_DIR/shared/code-path.sh"
code_file_repo "$FILE_PATH" || exit 0
SNAPSHOT="$CODE_REPO/SNAPSHOT.yaml"

# Extract task:/issue: from the focus block (from ^focus: to the next top-level key)
focus_value() {
  sed -n '/^focus:/,/^[^[:space:]]/p' "$SNAPSHOT" | grep -E "^[[:space:]]+$1:" | head -1 | sed -E "s/^[[:space:]]+$1:[[:space:]]*//" | sed 's/#.*//' | tr -d '"' | tr -d "'" | tr -d '[:space:]'
}
FOCUS_TASK=$(focus_value task)
FOCUS_ISSUE=$(focus_value issue)

if [ -z "$FOCUS_TASK" ] && [ -z "$FOCUS_ISSUE" ]; then
  cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Document-first rule (HC-001): No active task or issue in SNAPSHOT.yaml focus. Create or update the relevant task/issue before editing code files."
  }
}
EOF
  exit 0
fi

exit 0
