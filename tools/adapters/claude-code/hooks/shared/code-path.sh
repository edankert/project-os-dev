# Which files the hooks treat as code. Sourced, not run.
#
# Stated once here because document-first-gate.sh (HC-001) and
# main-edit-warning.sh (HC-015) must agree on it. The exempt paths are listed
# once in tools/instructions/HOOKS.md HC-001.

# code_file_repo <file-path> -> 0 when the path is a code file governed by a
# project-os repo, with that repo's directory in CODE_REPO; 1 otherwise.
code_file_repo() {
  local file=$1 dir session
  CODE_REPO=""

  # Documentation and config files are not code. tools/agents/check-docs-first.sh
  # cites the same list.
  case "$file" in
    */docs/*|*/tools/*|*SNAPSHOT.yaml|*CLAUDE.md|*CONTEXT.md|*README.md|*AGENTS.md|*LLM_BRIEF.md|*.cursor/*|*/.claude/*|*/.github/*|*.prettierrc|*.markdownlint*|*.yamllint*|*.gitignore|*.project-os-sync)
      return 1
      ;;
  esac

  # The TARGET file's repo governs the edit (cross-repo edits must gate against
  # the target's snapshot, not the session repo's).
  dir=$(dirname "$file")
  while [ -n "$dir" ] && [ "$dir" != "/" ] && [ "$dir" != "." ]; do
    if [ -f "$dir/SNAPSHOT.yaml" ]; then
      CODE_REPO="$dir"
      break
    fi
    dir=$(dirname "$dir")
  done
  if [ -z "$CODE_REPO" ]; then
    # The search up the tree found no SNAPSHOT.yaml. Fall back to the session
    # repo only for a relative path (src/main.py resolves there) or a path under
    # it; an absolute path outside every project-os repo, such as a scratchpad
    # or another repo, is not code to these hooks (project-os-dev ISS-0003,
    # point 3).
    session="${CLAUDE_PROJECT_DIR:-.}"
    case "$file" in
      /*)
        case "$file" in
          "$session"/*) CODE_REPO="$session" ;;
          *) return 1 ;;
        esac
        ;;
      *) CODE_REPO="$session" ;;
    esac
  fi

  # No SNAPSHOT.yaml: not a project-os repo.
  [ -f "$CODE_REPO/SNAPSHOT.yaml" ] || return 1
  # A template placeholder snapshot (template.replace_me: true) cannot carry
  # focus.
  if grep -qE '^[[:space:]]*replace_me:[[:space:]]*true' "$CODE_REPO/SNAPSHOT.yaml"; then
    return 1
  fi
  return 0
}
