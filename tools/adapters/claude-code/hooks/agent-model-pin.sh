#!/bin/bash
# HC-014: A hand-over runs on the model the routing table names
# Claude Code PreToolUse hook, matcher Agent|Task (project-os-cockpit, 2026-11-20;
# the routing table, project-os-cockpit FEAT-0187, 2026-11-21).
#
# A hand-over that passes no model is given the model that
# .claude/project-os-routing.json names for the main session's model, when that
# differs from the pin in .claude/agents/<type>.md. A hand-over that names any
# other model than the one that applies is denied, so the pins and the table
# generate-adapters.py writes are the ones that run. The check itself is in agent-model-pin.py; this
# wrapper only finds Python. It runs on hand-overs only, so starting Python is
# affordable. Fails open: a missing runtime must never block a hand-over.

command -v python3 >/dev/null 2>&1 || { cat >/dev/null; exit 0; }
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -f "$SCRIPT_DIR/agent-model-pin.py" ] || { cat >/dev/null; exit 0; }
exec python3 "$SCRIPT_DIR/agent-model-pin.py"
