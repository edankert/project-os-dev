#!/usr/bin/env python3
"""HC-014: a hand-over runs on the model the routing table names.

Claude Code lets the caller of the Agent tool (`Task` in older versions) pass
`model`, and a model passed on the call wins over the agent file's `model:`.
The pins in .claude/agents/*.md, written by tools/scripts/generate-adapters.py,
are a decision about cost (project-os-cockpit's model routing benchmark,
2026-11-20); a call that overrides one undoes it without anyone deciding to.

The same generator writes .claude/project-os-routing.json: for each model
family the main session may run, the model of each generated subagent
(project-os-cockpit FEAT-0187, TASK-0836). The model that applies to a call is
the table's cell for the main session's family when there is one, and the
agent file's pin otherwise.

The main session's model is not in the hook's input. It is learned, in order:
  1. the transcript: the last `api-request` record of the main thread
     (`querySource` `repl_main_thread`, or `sdk` under `claude -p`), read
     from the tail of the file only; failing that, the last main-thread
     assistant message's `message.model`;
  2. $ANTHROPIC_MODEL;
  3. `"model"` in .claude/settings.local.json, .claude/settings.json, then
     ~/.claude/settings.json;
  4. unknown, which changes nothing.
A call made by a subagent (`agent_id` in the input) does not use the table.

What the hook answers, for a plain `subagent_type` whose
$CLAUDE_PROJECT_DIR/.claude/agents/<type>.md pins a `model:`:
  - no `model` on the call, and the table's model differs from the pin:
    allow, with `updatedInput` holding the call plus the table's model as a
    family name (the Agent tool accepts only sonnet, opus, haiku or fable);
  - a `model` on the call that is not the model that applies: deny, naming it;
  - anything else: nothing, so the call goes on as it would without the hook.
Models compare as HC-011 compares: lower case, no `claude-` prefix, no date
or context suffix, and a bare family such as `opus` matches any model of
that family. Fails open on anything unexpected.
"""

import json
import os
import re
import sys
from pathlib import Path

PLAIN_NAME = re.compile(r"^[A-Za-z0-9_-]+$")
ROUTING_FILE = Path(".claude") / "project-os-routing.json"
#: The querySource of a main-session request: interactive, then `claude -p`.
MAIN_THREAD = ("repl_main_thread", "sdk")
#: How much of the transcript's end is read, tried in turn until a record is found.
TAIL_BYTES = (64 * 1024, 1024 * 1024, 8 * 1024 * 1024)
FAMILIES = ("fable", "opus", "sonnet", "haiku")


def model_key(name):
    """One spelling for a model name, as register.ts modelKey() spells it."""
    k = name.strip().lower()
    k = re.sub(r"\s*\([^)]*\)$", "", k)
    k = re.sub(r"\[[^\]]*\]$", "", k)
    k = re.sub(r"^claude[- ]", "", k)
    k = re.sub(r"[ .]", "-", k)
    k = re.sub(r"-\d{8}$", "", k)
    return k


def family(name):
    return model_key(name).split("-")[0]


def same_model(requested, pin):
    r, p = model_key(requested), model_key(pin)
    if not r or not p or r == p:
        return True
    if re.match(r"^[a-z]+$", r):
        return p.split("-")[0] == r
    if re.match(r"^[a-z]+$", p):
        return r.split("-")[0] == p
    return False


def pinned_model(agent_file):
    try:
        text = agent_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    fm = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not fm:
        return None
    m = re.search(r"^model:[ \t]*(.*?)[ \t]*$", fm.group(1), re.MULTILINE)
    if not m:
        return None
    value = re.sub(r"\s+#.*$", "", m.group(1)).strip().strip("\"'").strip()
    return value or None


def _text(value):
    return value.strip() if isinstance(value, str) and value.strip() else None


def _tail_records(path, size):
    """The JSON records in the last `size` bytes of the file, newest first."""
    with open(path, "rb") as fh:
        fh.seek(0, os.SEEK_END)
        end = fh.tell()
        start = max(0, end - size)
        fh.seek(start)
        data = fh.read()
    lines = data.split(b"\n")
    if start > 0:
        lines = lines[1:]  # the first line was cut by the seek
    out = []
    for line in reversed(lines):
        if b'"api-request"' not in line and b'"assistant"' not in line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            out.append(rec)
    return out, start == 0


def transcript_model(path):
    """The main session's model from the end of its transcript, or None."""
    if not isinstance(path, str) or not path:
        return None
    message = None
    for size in TAIL_BYTES:
        try:
            records, whole = _tail_records(path, size)
        except OSError:
            return None
        message = None
        for rec in records:
            if rec.get("type") == "api-request" and rec.get("querySource") in MAIN_THREAD:
                params = rec.get("params")
                request = _text(params.get("model")) if isinstance(params, dict) else None
                if request:
                    return request
            if message is None and rec.get("type") == "assistant" and rec.get("isSidechain") is not True:
                msg = rec.get("message")
                model = _text(msg.get("model")) if isinstance(msg, dict) else None
                if model and not model.startswith("<"):  # <synthetic> marks a message no model wrote
                    message = model
        if whole:
            break
    # No request record in the largest tail read: the newest assistant message.
    return message


def settings_model(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    return _text(data.get("model")) if isinstance(data, dict) else None


def main_model(data, root):
    """The main session's model and where it was found, or (None, None)."""
    found = transcript_model(data.get("transcript_path"))
    if found:
        return found, "transcript"
    found = _text(os.environ.get("ANTHROPIC_MODEL"))
    if found:
        return found, "ANTHROPIC_MODEL"
    home = os.environ.get("HOME")
    candidates = [root / ".claude" / "settings.local.json", root / ".claude" / "settings.json"]
    if home:
        candidates.append(Path(home) / ".claude" / "settings.json")
    for path in candidates:
        found = settings_model(path)
        if found:
            return found, str(path)
    return None, None


def routed_model(data, root, agent_type):
    """The table's model for this agent and the main session's model, or (None, None)."""
    if data.get("agent_id"):
        return None, None
    try:
        table = json.loads((root / ROUTING_FILE).read_text(encoding="utf-8")).get("by_main_model")
    except (OSError, UnicodeDecodeError, ValueError, AttributeError):
        return None, None
    if not isinstance(table, dict):
        return None, None
    main, _source = main_model(data, root)
    if not main:
        return None, None
    row = table.get(family(main))
    if not isinstance(row, dict):
        return None, None
    return _text(row.get(agent_type)), main


def answer(decision, **fields):
    out = {"hookEventName": "PreToolUse", "permissionDecision": decision}
    out.update(fields)
    print(json.dumps({"hookSpecificOutput": out}, indent=2))


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(data, dict):
        return 0
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        return 0
    agent_type = tool_input.get("subagent_type")
    if not isinstance(agent_type, str) or not PLAIN_NAME.match(agent_type):
        return 0
    requested = tool_input.get("model")
    if requested is not None and not isinstance(requested, str):
        return 0
    requested = _text(requested)
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".")
    agent_file = root / ".claude" / "agents" / ("%s.md" % agent_type)
    if not agent_file.is_file():
        return 0
    pin = pinned_model(agent_file)
    if not pin:
        return 0
    routed, main = routed_model(data, root, agent_type)
    applies = routed or pin

    if requested is None:
        if routed and not same_model(routed, pin) and family(routed) in FAMILIES:
            answer("allow",
                   permissionDecisionReason="project-os routing table: the main session runs %s, so '%s' runs %s (.claude/project-os-routing.json)."
                   % (main, agent_type, routed),
                   updatedInput=dict(tool_input, model=family(routed)))
        return 0
    if same_model(requested, applies):
        return 0
    if routed:
        where = ("the routing table in .claude/project-os-routing.json gives it %s for this main session "
                 "(the file's pin is %s)" % (routed, pin))
    else:
        where = "its model is pinned in .claude/agents/%s.md (%s)" % (agent_type, pin)
    answer("deny", permissionDecisionReason=(
        "The '%s' agent's model is set by project-os: %s. Make the call again without 'model'. "
        "The pins and the table are changed in tools/scripts/generate-adapters.py, not on the call."
        % (agent_type, where)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # fail open: a broken check must not block a hand-over
        sys.exit(0)
