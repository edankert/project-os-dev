#!/usr/bin/env bash
# The hand-over hooks and agents against recorded hook inputs (project-os-cockpit,
# Edwin 2026-11-20; HOOKS.md HC-008, HC-013 and HC-014).
# The execution-state hint names the three execution subagents; the reminder
# (handover-reminder.sh) speaks at call N and every 2N after it, counting only
# the main session's own calls in the current turn, and a Code Mode script
# once whatever it calls inside; the pin hook
# (main-edit-warning.sh, HC-015) warns once per turn at the main session's
# fourth edit call to code files or its first over 80 lines (project-os-dev
# TASK-0243); the pin hook
# (agent-model-pin.sh) gives a hand-over the model the routing table names for
# the main session's model, learned from a fake transcript, ANTHROPIC_MODEL or
# fake settings files, and denies a call that passes another model (TST-0119,
# project-os-cockpit FEAT-0187); the generator writes the five agent files and
# the routing table; hooks.json registers both hooks;
# --install-hooks adds the template hooks an existing hooks key lacks.
# Fixtures live under a tempdir, never this repo. Exit 0 = every assertion holds.
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
HOOKS="$ROOT/tools/adapters/claude-code/hooks"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
failures=0
n=0
check() { # check <description> <command...>
  n=$((n + 1))
  if "${@:2}" >/dev/null 2>&1; then echo "  ok   $1"; else echo "  FAIL $1"; failures=$((failures + 1)); fi
}

# -- HC-008: the execution-state hint names the three agents ------------------
mkdir -p "$TMP/doing"
cat > "$TMP/doing/SNAPSHOT.yaml" <<'YAML'
version: 1
template:
  replace_me: false
focus:
  task: "TASK-0001"
  phase: "PHASE-0001"
items:
  tasks:
    TASK-0001:
      file: docs/t.md
      status: doing
YAML
hint="$(printf '{"prompt":"x"}' | CLAUDE_PROJECT_DIR="$TMP/doing" bash "$HOOKS/model-routing-hint.sh" 2>/dev/null)"
check "hint, execution state: keeps the '(execution):' shape the plugin parses" grep -qF "is 'doing', phase PHASE-0001 (execution): " <<<"$hint"
check "hint, execution state: names 'implementer', 'closer' and 'scout'" \
  bash -c 'grep -qF "'"'"'implementer'"'"'" <<<"$0" && grep -qF "'"'"'closer'"'"'" <<<"$0" && grep -qF "'"'"'scout'"'"'" <<<"$0"' "$hint"
check "hint, execution state: states the two-minute rule and ends the turn" \
  bash -c 'grep -qF "over about two minutes goes to a background helper" <<<"$0" && grep -qF "then end your turn" <<<"$0"' "$hint"
check "hint, execution state: still sends an ambiguous ask to the 'planner'" grep -qF "'planner'" <<<"$hint"
lines=$(printf '%s\n' "$hint" | wc -l | tr -d ' ')
check "hint, execution state: within 3 lines and 600 characters ($lines lines, ${#hint} chars)" test "$lines" -le 3 -a "${#hint}" -le 600

# -- HC-013: the hand-over reminder -------------------------------------------
STATE="$TMP/state"; mkdir -p "$STATE"
# remind <session> <prompt> [tool] [extra json]
remind() {
  printf '{"session_id":"%s","prompt_id":"%s","tool_name":"%s","tool_input":{},"hook_event_name":"PostToolUse"%s}' \
    "$1" "$2" "${3:-Bash}" "${4:-}" | TMPDIR="$STATE" bash "$HOOKS/handover-reminder.sh"
}
silent=1
for i in $(seq 1 14); do [ -z "$(remind s1 p1)" ] || silent=0; done
check "reminder: silent for calls 1 to 14" test "$silent" -eq 1
out="$(remind s1 p1)"
check "reminder: speaks at call 15" grep -qF "this turn has made 15 tool calls in the main session" <<<"$out"
check "reminder: speaks as PostToolUse additionalContext" grep -qF '"hookEventName": "PostToolUse", "additionalContext"' <<<"$out"
check "reminder: names the three agents" grep -qF "hand it to 'implementer', 'closer' or 'scout' now" <<<"$out"
check "reminder: says to run it in the background and end the turn" grep -qF "run it in the background and end your turn" <<<"$out"
check "reminder: its output is JSON" python3 -c 'import json,sys; json.loads(sys.argv[1])' "$out"
silent=1
for i in $(seq 16 44); do [ -z "$(remind s1 p1)" ] || silent=0; done
check "reminder: silent for calls 16 to 44" test "$silent" -eq 1
out="$(remind s1 p1)"
check "reminder: speaks again at call 45" grep -qF "made 45 tool calls" <<<"$out"
for i in $(seq 1 13); do remind s1 p2 >/dev/null; done
out="$(remind s1 p2)"; check "reminder: a new prompt_id starts the count again (call 14 silent)" test -z "$out"
out="$(remind s1 p2 Bash ',"agent_id":"a1","agent_type":"implementer"')"
check "reminder: a subagent's call is silent" test -z "$out"
out="$(remind s1 p2 Agent)"; check "reminder: an Agent call is silent" test -z "$out"
out="$(remind s1 p2 Task)"; check "reminder: a Task call is silent" test -z "$out"
out="$(remind s1 p2)"
check "reminder: neither the subagent's call nor the hand-overs were counted (15th own call speaks)" grep -qF "made 15 tool calls" <<<"$out"
# Code Mode: the script is tool REPL with an ordinary id; a call it makes
# carries a tool_use_id starting "repl_"; Poll waits for the script's output.
out="$(for i in $(seq 1 40); do remind s5 p1 Read ',"tool_use_id":"repl_0000-'"$i"'"'; done)"
check "reminder: 40 calls made inside a Code Mode script are silent" test -z "$out"
out="$(for i in $(seq 1 20); do remind s5 p1 Poll ',"tool_use_id":"toolu_p'"$i"'"'; done)"
check "reminder: 20 Poll calls, which only wait, are silent" test -z "$out"
for i in $(seq 1 14); do remind s5 p1 REPL ',"tool_use_id":"toolu_r'"$i"'"' >/dev/null; done
out="$(remind s5 p1 REPL ',"tool_use_id":"toolu_r15"')"
check "reminder: each script counts once and nothing inside it did (15th script speaks)" grep -qF "made 15 tool calls" <<<"$out"
out="$(PROJECT_OS_HANDOVER_AFTER=1 remind s6 p1 Bash ',"tool_use_id":"toolu_x","tool_response":{"stdout":"\"tool_use_id\":\"repl_1\""}')"
check "reminder: a direct call whose output quotes a script call's id is still counted" grep -qF "made 1 tool calls" <<<"$out"
out="$(for i in $(seq 1 20); do PROJECT_OS_HANDOVER_AFTER=0 remind s0 p1; done)"
check "reminder: PROJECT_OS_HANDOVER_AFTER=0 silences it" test -z "$out"
out="$(for i in $(seq 1 20); do PROJECT_OS_HANDOVER_AFTER=off remind s9 p1; done)"
check "reminder: a non-number PROJECT_OS_HANDOVER_AFTER silences it" test -z "$out"
out="$(for i in 1 2; do PROJECT_OS_HANDOVER_AFTER=3 remind s3 p1; done)"
check "reminder: PROJECT_OS_HANDOVER_AFTER=3 is silent at 1 and 2" test -z "$out"
out="$(PROJECT_OS_HANDOVER_AFTER=3 remind s3 p1)"
check "reminder: PROJECT_OS_HANDOVER_AFTER=3 speaks at 3" grep -qF "made 3 tool calls" <<<"$out"
out="$(for i in $(seq 1 20); do printf '{"session_id":"s4","tool_name":"Bash","tool_input":{}}' | TMPDIR="$STATE" bash "$HOOKS/handover-reminder.sh"; done)"
check "reminder: input without prompt_id is silent" test -z "$out"
out="$(printf 'not json' | TMPDIR="$STATE" bash "$HOOKS/handover-reminder.sh")"; rc=$?
check "reminder: bad input fails open" test "$rc" -eq 0 -a -z "$out"
for i in $(seq 1 15); do remind '../evil/id' p1 >/dev/null; done
check "reminder: a session id is sanitised before it names a file" bash -c '[ ! -e "$0/../evil" ] && ls "$0" | grep -q "project-os-handover-.._evil_id"' "$STATE"

# It names estimate.py only when the session has no open estimate. The estimate
# files are written by estimate.py itself, so the two agree on the format.
EST="$TMP/estrepo"; mkdir -p "$EST"
estimate() { python3 "$ROOT/tools/scripts/estimate.py" --repo-root "$EST" "$@"; }
# speak <session>: the reminder's output at its first speaking call, in $EST.
speak() { CLAUDE_PROJECT_DIR="$EST" PROJECT_OS_HANDOVER_AFTER=1 remind "$1" p1; }
out="$(speak e1)"
check "reminder, no estimate: names estimate.py" grep -qF "tools/scripts/estimate.py --minutes" <<<"$out"
check "reminder, no estimate: its output is still JSON" python3 -c 'import json,sys; json.loads(sys.argv[1])' "$out"
estimate --session e2 --minutes 25 --range 15-40 --may-need 'a "finished": null in the text' >/dev/null
out="$(speak e2)"
check "reminder, open estimate: still speaks" grep -qF "made 1 tool calls" <<<"$out"
check "reminder, open estimate: does not name estimate.py" bash -c '! grep -qF estimate.py <<<"$0"' "$out"
estimate --session e3 --minutes 25 --range 15-40 --may-need 'a "finished": null in the text' >/dev/null
estimate --session e3 --finish
out="$(speak e3)"
check "reminder, finished estimate: names estimate.py, whatever its text quotes" grep -qF "estimate.py --minutes" <<<"$out"
estimate --session 'a/b' --minutes 5 --range 4-6 >/dev/null
out="$(speak 'a/b')"
check "reminder, an id with a slash: finds the file estimate.py named" bash -c '! grep -qF estimate.py <<<"$0"' "$out"
printf 'gitdir: /x/.git/worktrees/two\n' > "$EST/.git"
out="$(speak e4)"
check "reminder, a second git worktree: does not name estimate.py" bash -c 'grep -qF "tool calls" <<<"$0" && ! grep -qF estimate.py <<<"$0"' "$out"
rm "$EST/.git"

# -- HC-016: the estimate reminder (project-os-dev TASK-0245) ------------------
ER="$TMP/er"; mkdir -p "$ER"
NOTE="$ER/docs/features/x/plan/tasks/TASK-0001-a.md"
ERF() { printf '%s/.project-os/estimates/%s.json' "$ER" "$1"; }
# open_est <session> [minutes since the save]: an estimate by estimate.py itself,
# 30 minutes (20-45), dated back.
open_est() {
  python3 "$ROOT/tools/scripts/estimate.py" --repo-root "$ER" --session "$1" --minutes 30 --range 20-45 >/dev/null
  age_est "$1" "${2:-18}"
}
# age_est <session> <minutes>: date the last save back, and forget any reminder.
age_est() {
  rm -f "$ER/.project-os/estimates/$1.reminded"
  python3 - "$(ERF "$1")" "$2" <<'PY'
import json, sys, time
path, ago = sys.argv[1], int(sys.argv[2])
data = json.load(open(path))
data["updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - ago * 60))
json.dump(data, open(path, "w"), indent=1)
PY
}
remind_est() { CLAUDE_PROJECT_DIR="$ER" bash "$HOOKS/estimate-reminder.sh"; }
# note_prompt <session> <summary> [prefix] [extra json key, value]
note_prompt() {
  python3 - "$@" <<'PY' | remind_est
import json, sys
session, summary = sys.argv[1:3]
prefix = sys.argv[3] if len(sys.argv) > 3 else ""
body = "<task-notification>\n<task-id>a1</task-id>\n<status>completed</status>\n<summary>%s</summary>\n</task-notification>" % summary
data = {"session_id": session, "prompt_id": "p", "hook_event_name": "UserPromptSubmit", "prompt": prefix + body}
if len(sys.argv) > 5:
    data[sys.argv[4]] = sys.argv[5]
print(json.dumps(data, separators=(",", ":")))
PY
}
helper() { note_prompt "$1" 'Agent "Implement TASK-0001" finished'; }
# edited <session> <old> <new> [shape] [file] [tool] [extra key, value]: a
# PostToolUse input. Shapes: patch (a direct call), bare (no patch, as a call
# from a Code Mode script may report), create (a Write of a new file).
edited() {
  python3 - "$@" <<'PY' | remind_est
import json, sys
session, old, new, shape, path, tool = (sys.argv[1:] + [None] * 6)[:6]
shape, tool = shape or "patch", tool or "Edit"
ti = {"file_path": path}
ti.update({"content": new} if tool == "Write" else {"old_string": old, "new_string": new})
resp = {"filePath": path, "userModified": False}
if shape == "create":
    resp = {"type": "create", "filePath": path, "content": new, "structuredPatch": []}
elif shape == "patch":
    lines = [" id: TASK-0001"] + ["-" + l for l in old.split("\n")] + ["+" + l for l in new.split("\n")]
    resp.update(originalFile=old, structuredPatch=[{"oldStart": 1, "lines": lines}])
data = {"session_id": session, "hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": ti, "tool_response": resp}
if len(sys.argv) > 8:
    data[sys.argv[7]] = sys.argv[8]
print(json.dumps(data, separators=(",", ":")))
PY
}
done_edit() { edited "$1" 'status: doing' 'status: done' "${2:-patch}" "$NOTE"; }
says() { grep -qF -- "$2" <<<"$1"; }

open_est h1
before="$(cat "$(ERF h1)")"
out="$(helper h1)"
check "estimate reminder: a finished helper brings it" says "$out" "project-os: A helper finished. The saved time is back ~"
check "estimate reminder: it is UserPromptSubmit additionalContext, as JSON" python3 -c 'import json,sys; o=json.loads(sys.argv[1])["hookSpecificOutput"]; assert o["hookEventName"]=="UserPromptSubmit" and o["additionalContext"]' "$out"
check "estimate reminder: names the three local times and the age of the save" python3 - "$out" "$(ERF h1)" <<'PY'
import calendar, json, sys, time
data = json.load(open(sys.argv[2]))
def clock(key):
    then = time.localtime(calendar.timegm(time.strptime(data[key], "%Y-%m-%dT%H:%M:%SZ")))
    return time.strftime("%H:%M" if then[:3] == time.localtime()[:3] else "%a %H:%M", then)
want = "back ~%s (%s–%s), last set 18 min ago" % (clock("back"), clock("earliest"), clock("latest"))
assert want in json.loads(sys.argv[1])["hookSpecificOutput"]["additionalContext"], want
PY
check "estimate reminder: says how to revise, or that it still holds" says "$out" "Revise it with python3 tools/scripts/estimate.py --minutes N --range LO-HI, or say that it still holds."
check "estimate reminder: the estimate file is left as it was" test "$(cat "$(ERF h1)")" = "$before"
out="$(helper h1)"; check "estimate reminder: a second helper seconds later says nothing" test -z "$out"
printf '%s\n' "$(($(date +%s) - 180))" > "$ER/.project-os/estimates/h1.reminded"
out="$(helper h1)"; check "estimate reminder: it speaks again three minutes later, also with nothing saved" says "$out" "A helper finished."
open_est h2 1; out="$(helper h2)"; check "estimate reminder: silent for an estimate saved a minute ago" test -z "$out"
age_est h2 3; out="$(helper h2)"; check "estimate reminder: speaks three minutes after the save" says "$out" "last set 3 min ago"
open_est h3; out="$(note_prompt h3 'Dynamic workflow "review" completed')"
check "estimate reminder: a finished workflow is a helper" says "$out" "A helper finished."
open_est h4
out="$(note_prompt h4 'Background command "npm test" completed (exit code 0)')"
check "estimate reminder: a background shell command is not a helper" test -z "$out"
out="$(note_prompt h4 'Monitor event: "the log"')"; check "estimate reminder: a monitor's event is not a helper" test -z "$out"
out="$(printf '{"session_id":"h4","hook_event_name":"UserPromptSubmit","prompt":"how far is it?"}' | remind_est)"
check "estimate reminder: an ordinary prompt brings none" test -z "$out"
out="$(note_prompt h4 'Agent "x" finished' 'What does this mean: ')"
check "estimate reminder: a prompt that only quotes a notification brings none" test -z "$out"
out="$(note_prompt h4 'Agent "x" finished' '' agent_id a9)"
check "estimate reminder: a sub-agent's prompt is silent" test -z "$out"
for off in 0 off; do
  out="$(PROJECT_OS_ESTIMATE_REMINDER=$off helper h4)"; check "estimate reminder: PROJECT_OS_ESTIMATE_REMINDER=$off turns it off" test -z "$out"
done
out="$(helper h4)"; check "estimate reminder: and none of those used up the reminder" says "$out" "A helper finished."
out="$(helper h-none)"; check "estimate reminder: no estimate, no reminder" test -z "$out"
open_est h5; python3 "$ROOT/tools/scripts/estimate.py" --repo-root "$ER" --session h5 --finish
age_est h5 18; out="$(helper h5)"; check "estimate reminder: a finished estimate brings none" test -z "$out"
open_est h6; python3 - "$(ERF h6)" <<'PY'
import json, sys, time
data = json.load(open(sys.argv[1]))
for key, ago in (("earliest", 30), ("back", 20), ("latest", 10)):
    data[key] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - ago * 60))
json.dump(data, open(sys.argv[1], "w"), indent=1)
PY
out="$(helper h6)"
check "estimate reminder: a passed latest time is said to have passed" says "$out" "), has passed; it was last set 18 min ago."
check "estimate reminder: and then it does not offer that the time still holds" bash -c '! grep -qF "still holds" <<<"$0"' "$out"
open_est h7; printf 'gitdir: /x/.git/worktrees/two\n' > "$ER/.git"
out="$(helper h7)"; check "estimate reminder: silent in a second git worktree" test -z "$out"
rm "$ER/.git"

open_est t1; out="$(done_edit t1)"
check "estimate reminder: a task note set to done brings it" says "$out" "project-os: A task is done. The saved time is back ~"
check "estimate reminder: as PostToolUse additionalContext" python3 -c 'import json,sys; assert json.loads(sys.argv[1])["hookSpecificOutput"]["hookEventName"]=="PostToolUse"' "$out"
open_est t2; out="$(done_edit t2 bare)"
check "estimate reminder: also for an edit that reports no patch" says "$out" "A task is done."
open_est t3; out="$(edited t3 $'a: 1\nstatus: review\nb' $'a: 1\nstatus: "done"  # ok\nb' bare "$NOTE")"
check "estimate reminder: no patch, a longer edit, a quoted value with a comment" says "$out" "A task is done."
open_est t4; out="$(edited t4 'doing' 'done' patch "$NOTE")"
check "estimate reminder: a patch without its added line stays quiet" test -z "$out"
out="$(edited t4 'status: doing' $'status: done' patch "$NOTE" Write)"
check "estimate reminder: a Write that changes the status brings it" says "$out" "A task is done."
open_est t5
for case in "patch|status: done|status: done" "bare|status: done|status: done" "patch|status: doing|status: review" "bare|status: doing|status: review" \
  "bare|x|status: done is what that means" "bare|- [ ] box|- [x] box"; do
  IFS='|' read -r shape old new <<<"$case"
  out="$(edited t5 "$old" "$new" "$shape" "$NOTE")"
  check "estimate reminder: no transition to done, $shape, '$old' to '$new'" test -z "$out"
done
out="$(edited t5 '' 'status: done' create "$NOTE" Write)"
check "estimate reminder: a new note written as done brings none" test -z "$out"
out="$(edited t5 'status: doing' 'status: done' patch "$ER/docs/issues/ISS-0001-a.md")"
check "estimate reminder: an issue note is not a task note" test -z "$out"
out="$(edited t5 'status: doing' 'status: done' patch "$NOTE" Bash)"
check "estimate reminder: another tool brings none" test -z "$out"
out="$(edited t5 'status: doing' 'status: done' patch "$NOTE" Edit agent_id a9)"
check "estimate reminder: a sub-agent setting a task done is silent" test -z "$out"
out="$(done_edit t5)"; check "estimate reminder: and the main session's edit then speaks" says "$out" "A task is done."
out="$(helper t5)"; check "estimate reminder: a helper finishing seconds after a done task says nothing more" test -z "$out"
out="$(done_edit t-none)"; check "estimate reminder: a task done without an estimate brings none" test -z "$out"
err="$(printf 'not json' | remind_est 2>&1)"; rc=$?
check "estimate reminder: bad input fails open" test "$rc" -eq 0 -a -z "$err"
open_est f1; printf '{"finished": nul' > "$(ERF f1)"
err="$(helper f1 2>&1)"; rc=$?
check "estimate reminder: a damaged estimate file fails open" test "$rc" -eq 0 -a -z "$err"
open_est f2; mkdir -p "$TMP/nopy"; printf '#!/bin/sh\nexit 127\n' > "$TMP/nopy/python3"; chmod +x "$TMP/nopy/python3"
input="$(printf '{"session_id":"f2","prompt":"<task-notification><summary>Agent \\"x\\" finished</summary>"}')"
err="$(PATH="$TMP/nopy:$PATH" remind_est <<<"$input" 2>&1)"; rc=$?
check "estimate reminder: a python3 that does not run fails open" test "$rc" -eq 0 -a -z "$err"
check "estimate reminder: (the same input speaks with python3)" says "$(remind_est <<<"$input")" "A helper finished."
check "hooks.json: estimate-reminder.sh runs on UserPromptSubmit and on PostToolUse Write|Edit, and nowhere else" python3 - "$ROOT/tools/adapters/claude-code/hooks.json" <<'PY'
import json, sys
hooks = json.load(open(sys.argv[1]))["hooks"]
got = sorted((e, g.get("matcher", "")) for e in hooks for g in hooks[e] for h in g["hooks"] if "estimate-reminder.sh" in h["command"])
assert got == [("PostToolUse", "Write|Edit"), ("UserPromptSubmit", "")], got
PY
check "estimate-reminder.sh is executable" test -x "$HOOKS/estimate-reminder.sh"

# -- The generator writes five agents -----------------------------------------
GEN="$TMP/gen"; mkdir -p "$GEN/tools/skills"
python3 "$ROOT/tools/scripts/generate-adapters.py" --repo-root "$GEN" >/dev/null 2>&1
count=$(ls "$GEN/.claude/agents"/*.md 2>/dev/null | wc -l | tr -d ' ')
check "generator: writes five Claude agent files ($count)" test "$count" -eq 5
count=$(ls "$GEN/.codex/agents"/*.toml 2>/dev/null | wc -l | tr -d ' ')
check "generator: writes five Codex agent profiles ($count)" test "$count" -eq 5
check "generator: implementer is pinned to claude-opus-5-6" grep -qx "model: claude-opus-5-6" "$GEN/.claude/agents/implementer.md"
check "generator: closer is pinned to claude-sonnet-5-6" grep -qx "model: claude-sonnet-5-6" "$GEN/.claude/agents/closer.md"
check "generator: scout is pinned to claude-sonnet-5-6" grep -qx "model: claude-sonnet-5-6" "$GEN/.claude/agents/scout.md"
check "generator: the three new agents carry no effort line" bash -c '! grep -q "^effort:" "$0/implementer.md" "$0/closer.md" "$0/scout.md"' "$GEN/.claude/agents"
check "generator: the Codex profiles carry no model pin" bash -c '! grep -q "^model" "$0"/*.toml' "$GEN/.codex/agents"
check "generator: --check passes on its own output" python3 "$ROOT/tools/scripts/generate-adapters.py" --repo-root "$GEN" --check

# -- The generator writes the routing table ------------------------------------
ROUTING="$GEN/.claude/project-os-routing.json"
check "generator: writes .claude/project-os-routing.json" test -f "$ROUTING"
check "generator: the table's Fable row equals the five agent files' pins" python3 - "$ROUTING" "$GEN/.claude/agents" <<'PY'
import json, re, sys
from pathlib import Path
row = json.load(open(sys.argv[1]))["by_main_model"]["fable"]
pins = {p.stem: re.search(r"^model: (.+)$", p.read_text(), re.M).group(1) for p in Path(sys.argv[2]).glob("*.md")}
sys.exit(0 if row == pins and len(row) == 5 else 1)
PY
check "generator: the Opus row differs from the Fable row only in implementer, on claude-sonnet-5-6" python3 - "$ROUTING" <<'PY'
import json, sys
t = json.load(open(sys.argv[1]))["by_main_model"]
diff = {k: t["opus"][k] for k in t["opus"] if t["opus"][k] != t["fable"].get(k)}
sys.exit(0 if sorted(t) == ["fable", "opus"] and diff == {"implementer": "claude-sonnet-5-6"} and t["opus"].keys() == t["fable"].keys() else 1)
PY
cp "$ROUTING" "$TMP/routing.json"
python3 - "$ROUTING" <<'PY'
import json, sys
t = json.load(open(sys.argv[1])); t["by_main_model"]["opus"]["closer"] = "claude-opus-5-5"
open(sys.argv[1], "w").write(json.dumps(t, indent=2) + "\n")
PY
out="$(python3 "$ROOT/tools/scripts/generate-adapters.py" --repo-root "$GEN" --check 2>&1)"; rc=$?
check "generator: --check reports a hand-edited routing table as stale" bash -c '[ "$0" -eq 1 ] && grep -qF "STALE .claude/project-os-routing.json" <<<"$1"' "$rc" "$out"
python3 "$ROOT/tools/scripts/generate-adapters.py" --repo-root "$GEN" >/dev/null 2>&1
check "generator: a run restores the routing table" cmp -s "$ROUTING" "$TMP/routing.json"

# -- HC-014: a hand-over runs on the model the routing table names -------------
printf -- '---\nname: nomodel\ndescription: x\n---\n\nBody.\n' > "$GEN/.claude/agents/nomodel.md"
# The hook reads the main session's model from ANTHROPIC_MODEL and from
# ~/.claude/settings.json too, so every call runs with neither of the
# caller's: an empty fake home, and ANTHROPIC_MODEL unset unless a case sets it.
FAKEHOME="$TMP/home"; mkdir -p "$FAKEHOME"
# hand <subagent_type> <model, or - for none> [extra input json] [NAME=value...]
hand() {
  local m=""
  [ "$2" != "-" ] && m=',"model":"'"$2"'"'
  printf '{"session_id":"s","tool_name":"Agent","tool_use_id":"toolu_01","hook_event_name":"PreToolUse","tool_input":{"description":"d","prompt":"x","subagent_type":"%s"%s}%s}' "$1" "$m" "${3:-}" \
    | env -u ANTHROPIC_MODEL HOME="$FAKEHOME" CLAUDE_PROJECT_DIR="${REPO:-$GEN}" "${@:4}" bash "$HOOKS/agent-model-pin.sh"
}
# pin <subagent_type> [model]: a call with no transcript and no other source,
# so the main model is unknown and the file's pin applies, as before the table.
pin() { hand "$1" "${2:--}"; }
# transcript <file> <record...>: req:<querySource>:<model>, msg:<model>,
# side:<model> (a subagent's message) and pad:<bytes>, oldest first.
transcript() { python3 - "$@" <<'PY'
import json, sys
with open(sys.argv[1], "w") as fh:
    for spec in sys.argv[2:]:
        kind, _, rest = spec.partition(":")
        if kind == "req":
            qs, _, model = rest.rpartition(":")
            rec = {"type": "api-request", "sessionId": "s", "version": "2.1.330", "querySource": qs, "params": {"model": model, "max_tokens": 64000}}
        elif kind in ("msg", "side"):
            rec = {"type": "assistant", "isSidechain": kind == "side", "message": {"model": rest, "role": "assistant", "content": []}}
        elif kind == "pad":
            rec = {"type": "user", "message": {"role": "user", "content": "p" * (int(rest) - 60)}}
        fh.write(json.dumps(rec) + "\n")
        if kind == "req":
            fh.write(json.dumps({"type": "last-prompt"}) + "\n")
PY
}
via() { printf ',"transcript_path":"%s"' "$1"; }
T="$TMP/transcripts"; mkdir -p "$T"
transcript "$T/opus.jsonl" req:repl_main_thread:claude-opus-5-5
transcript "$T/fable.jsonl" req:repl_main_thread:claude-fable-5-2
transcript "$T/sonnet.jsonl" req:repl_main_thread:claude-sonnet-5-5
# is_rewrite <json> <model>: allow, with the whole tool_input plus that model.
is_rewrite() { python3 - "$1" "$2" <<'PY'
import json, sys
o = json.loads(sys.argv[1])["hookSpecificOutput"]
want = {"description": "d", "prompt": "x", "subagent_type": "implementer", "model": sys.argv[2]}
sys.exit(0 if o["permissionDecision"] == "allow" and o["updatedInput"] == want else 1)
PY
}
out="$(pin implementer fable)"
check "pin: implementer with model fable is denied" grep -qF '"permissionDecision": "deny"' <<<"$out"
check "pin: the denial names the agent file and the pin" grep -qF ".claude/agents/implementer.md (claude-opus-5-6). Make the call again without 'model'." <<<"$out"
out="$(pin implementer)"; check "pin: implementer with no model is allowed" test -z "$out"
out="$(pin implementer opus)"; check "pin: model opus is allowed against an Opus pin" test -z "$out"
out="$(pin implementer claude-opus-5-6)"; check "pin: model claude-opus-5-6 is allowed against an Opus pin" test -z "$out"
out="$(pin closer opus)"; check "pin: model opus is denied against a Sonnet pin" grep -qF deny <<<"$out"
out="$(pin Explore haiku)"; check "pin: an agent type with no file is allowed" test -z "$out"
out="$(pin nomodel fable)"; check "pin: an agent file with no model: is allowed" test -z "$out"
out="$(pin '../agents/implementer' fable)"; check "pin: a type that is not a plain name is allowed" test -z "$out"
out="$(printf 'not json' | CLAUDE_PROJECT_DIR="$GEN" bash "$HOOKS/agent-model-pin.sh")"; rc=$?
check "pin: bad input fails open" test "$rc" -eq 0 -a -z "$out"

# The rewrite, the allow and the refusal, by the main session's model.
out="$(hand implementer - "$(via "$T/opus.jsonl")")"
check "route, Opus main: implementer with no model is allowed with updatedInput = the call + model sonnet" is_rewrite "$out" sonnet
check "route, Opus main: the rewrite says why" grep -qF "the main session runs claude-opus-5-5, so 'implementer' runs claude-sonnet-5-6" <<<"$out"
out="$(hand closer - "$(via "$T/opus.jsonl")")"; check "route, Opus main: closer with no model is not rewritten" test -z "$out"
out="$(hand planner - "$(via "$T/opus.jsonl")")"; check "route, Opus main: planner with no model is not rewritten" test -z "$out"
out="$(hand scout - "$(via "$T/opus.jsonl")")"; check "route, Opus main: scout with no model is not rewritten" test -z "$out"
out="$(hand independent-reviewer - "$(via "$T/opus.jsonl")")"; check "route, Opus main: independent-reviewer with no model is not rewritten" test -z "$out"
out="$(hand implementer sonnet "$(via "$T/opus.jsonl")")"; check "route, Opus main: implementer passing sonnet (the table's model) is allowed" test -z "$out"
out="$(hand implementer claude-sonnet-5-6 "$(via "$T/opus.jsonl")")"; check "route, Opus main: implementer passing claude-sonnet-5-6 is allowed" test -z "$out"
out="$(hand implementer opus "$(via "$T/opus.jsonl")")"
check "route, Opus main: implementer passing opus (its file's pin) is denied" grep -qF '"permissionDecision": "deny"' <<<"$out"
check "route, Opus main: the denial names the table's model" grep -qF "gives it claude-sonnet-5-6 for this main session (the file's pin is claude-opus-5-6). Make the call again without 'model'." <<<"$out"
out="$(hand closer opus "$(via "$T/opus.jsonl")")"; check "route, Opus main: closer passing opus is denied" grep -qF deny <<<"$out"
out="$(hand implementer - "$(via "$T/fable.jsonl")")"; check "route, Fable main: implementer with no model is not rewritten" test -z "$out"
out="$(hand implementer opus "$(via "$T/fable.jsonl")")"; check "route, Fable main: implementer passing opus is allowed" test -z "$out"
out="$(hand implementer sonnet "$(via "$T/fable.jsonl")")"
check "route, Fable main: implementer passing sonnet is denied, naming claude-opus-5-6" grep -qF "gives it claude-opus-5-6 for this main session" <<<"$out"
out="$(hand implementer - "$(via "$T/sonnet.jsonl")")"; check "route, Sonnet main (no row): nothing is rewritten" test -z "$out"
out="$(hand implementer - "$(via "$T/opus.jsonl"),\"tool_use_id\":\"repl_0123-1\"")"
check "route: a call inside a Code Mode script (repl_ id) is rewritten like any other" is_rewrite "$out" sonnet
out="$(hand implementer - "$(via "$T/opus.jsonl"),\"agent_id\":\"a1\",\"agent_type\":\"planner\"")"
check "route: a subagent's call (agent_id) is not rewritten" test -z "$out"
out="$(hand implementer sonnet "$(via "$T/opus.jsonl"),\"agent_id\":\"a1\"")"
check "route: a subagent's call is checked against the file's pin, as before" grep -qF ".claude/agents/implementer.md (claude-opus-5-6)" <<<"$out"
NOTABLE="$TMP/notable"; mkdir -p "$NOTABLE/.claude"; cp -R "$GEN/.claude/agents" "$NOTABLE/.claude/agents"
out="$(REPO="$NOTABLE" hand implementer - "$(via "$T/opus.jsonl")")"; check "route: a repo with no routing file is not rewritten" test -z "$out"

# Where the main session's model comes from, in order.
transcript "$T/switched.jsonl" req:repl_main_thread:claude-fable-5-2 msg:claude-fable-5-2 req:repl_main_thread:claude-opus-5-5
out="$(hand implementer - "$(via "$T/switched.jsonl")")"; check "source: the last main-thread request wins over older records" is_rewrite "$out" sonnet
transcript "$T/sdk.jsonl" req:sdk:claude-opus-5-5
out="$(hand implementer - "$(via "$T/sdk.jsonl")")"; check "source: a claude -p request (querySource sdk) counts" is_rewrite "$out" sonnet
transcript "$T/agentreq.jsonl" req:repl_main_thread:claude-fable-5-2 req:agent:custom:x:claude-opus-5-5
out="$(hand implementer - "$(via "$T/agentreq.jsonl")")"; check "source: a subagent's request record is skipped" test -z "$out"
transcript "$T/msgonly.jsonl" msg:claude-opus-5-5 side:claude-fable-5-2 'msg:<synthetic>'
out="$(hand implementer - "$(via "$T/msgonly.jsonl")")"
check "source: with no request record, the last main-thread message counts (subagent and <synthetic> skipped)" is_rewrite "$out" sonnet
out="$(hand implementer - "$(via "$T/fable.jsonl")" ANTHROPIC_MODEL=opus)"; check "source: the transcript wins over ANTHROPIC_MODEL" test -z "$out"
out="$(hand implementer - "" ANTHROPIC_MODEL=opus)"; check "source: ANTHROPIC_MODEL when there is no transcript" is_rewrite "$out" sonnet
out="$(hand implementer - "$(via "$T/none.jsonl")" ANTHROPIC_MODEL=opus)"; check "source: ANTHROPIC_MODEL when the transcript does not exist" is_rewrite "$out" sonnet
transcript "$T/empty.jsonl" pad:200
out="$(hand implementer - "$(via "$T/empty.jsonl")" ANTHROPIC_MODEL=opus)"; check "source: ANTHROPIC_MODEL when the transcript names no model" is_rewrite "$out" sonnet
S1="$TMP/s1"; mkdir -p "$S1/.claude"; cp -R "$GEN/.claude/agents" "$GEN/.claude/project-os-routing.json" "$S1/.claude/"
printf '{"model": "opus"}\n' > "$S1/.claude/settings.json"
out="$(REPO="$S1" hand implementer -)"; check "source: .claude/settings.json" is_rewrite "$out" sonnet
out="$(REPO="$S1" hand implementer - "" ANTHROPIC_MODEL=fable)"; check "source: ANTHROPIC_MODEL wins over .claude/settings.json" test -z "$out"
printf '{"model": "fable"}\n' > "$S1/.claude/settings.local.json"
out="$(REPO="$S1" hand implementer -)"; check "source: .claude/settings.local.json wins over .claude/settings.json" test -z "$out"
printf '{"model": ' > "$S1/.claude/settings.local.json"
out="$(REPO="$S1" hand implementer -)"; check "source: an unreadable settings.local.json is skipped" is_rewrite "$out" sonnet
rm -f "$S1/.claude/settings.local.json" "$S1/.claude/settings.json"
mkdir -p "$TMP/home2/.claude"; printf '{"model": "claude-opus-5-5[1m]"}\n' > "$TMP/home2/.claude/settings.json"
out="$(REPO="$S1" hand implementer - "" HOME="$TMP/home2")"; check "source: ~/.claude/settings.json last" is_rewrite "$out" sonnet
out="$(REPO="$S1" hand implementer -)"; check "source: none of them gives a model, so nothing changes" test -z "$out"
out="$(REPO="$S1" hand implementer fable)"; check "source: none of them, and the file's pin still refuses another model" grep -qF ".claude/agents/implementer.md (claude-opus-5-6)" <<<"$out"

# Only the tail of the transcript is read, and the hook fails open.
transcript "$T/large.jsonl" req:repl_main_thread:claude-fable-5-2 pad:400000 pad:400000 pad:400000 pad:400000 pad:400000 req:repl_main_thread:claude-opus-5-5 pad:100000
out="$(hand implementer - "$(via "$T/large.jsonl")")"
check "tail: a 2 MB transcript whose last main-thread request is 100 KB from its end gives Opus" is_rewrite "$out" sonnet
transcript "$T/deep.jsonl" req:repl_main_thread:claude-opus-5-5 $(for i in $(seq 1 10); do printf 'pad:1000000 '; done)
out="$(hand implementer - "$(via "$T/deep.jsonl")")"
check "tail: a request 10 MB from the end is beyond what is read, so nothing changes" test -z "$out"
out="$(hand implementer - "$(via "$T")")"; rc=$?
check "fail open: an unreadable transcript (a directory) lets the call through unchanged" test "$rc" -eq 0 -a -z "$out"
out="$(hand implementer - "$(via "$T")" ANTHROPIC_MODEL=opus)"
check "fail open: an unreadable transcript falls through to ANTHROPIC_MODEL" is_rewrite "$out" sonnet
BADTABLE="$TMP/badtable"; mkdir -p "$BADTABLE/.claude"; cp -R "$GEN/.claude/agents" "$BADTABLE/.claude/agents"
printf '{"by_main_model": ' > "$BADTABLE/.claude/project-os-routing.json"
out="$(REPO="$BADTABLE" hand implementer - "$(via "$T/opus.jsonl")")"; rc=$?
check "fail open: an unreadable routing table lets the call through unchanged" test "$rc" -eq 0 -a -z "$out"

# -- hooks.json registers both hooks --------------------------------------------
check "hooks.json: handover-reminder.sh runs on PostToolUse with no matcher" python3 - "$ROOT/tools/adapters/claude-code/hooks.json" handover-reminder.sh PostToolUse "" <<'PY'
import json, sys
hooks = json.load(open(sys.argv[1]))["hooks"]
groups = [g for g in hooks.get(sys.argv[3], []) if g.get("matcher", "") == sys.argv[4]]
sys.exit(0 if any(sys.argv[2] in h.get("command", "") for g in groups for h in g.get("hooks", [])) else 1)
PY
check "hooks.json: agent-model-pin.sh runs on PreToolUse for Agent|Task" python3 - "$ROOT/tools/adapters/claude-code/hooks.json" agent-model-pin.sh PreToolUse "Agent|Task" <<'PY'
import json, sys
hooks = json.load(open(sys.argv[1]))["hooks"]
groups = [g for g in hooks.get(sys.argv[3], []) if g.get("matcher", "") == sys.argv[4]]
sys.exit(0 if any(sys.argv[2] in h.get("command", "") for g in groups for h in g.get("hooks", [])) else 1)
PY

# -- HC-015: the main session's own code edits (project-os-dev TASK-0243) --------
check "hooks.json: main-edit-warning.sh runs on PreToolUse for Write|Edit" python3 - "$ROOT/tools/adapters/claude-code/hooks.json" <<'PY'
import json, sys
hooks = json.load(open(sys.argv[1]))["hooks"]
groups = [g for g in hooks["PreToolUse"] if g.get("matcher") == "Write|Edit"]
sys.exit(0 if any("main-edit-warning.sh" in h["command"] for g in groups for h in g["hooks"]) else 1)
PY
check "main-edit-warning.sh is executable" test -x "$HOOKS/main-edit-warning.sh"

PROJ="$TMP/proj"; OUTSIDE="$TMP/outside"; PLACE="$TMP/placeholder"; EDITS="$TMP/edits"
mkdir -p "$PROJ/src" "$PROJ/docs" "$OUTSIDE" "$PLACE" "$EDITS"
printf 'template:\n  replace_me: false\nfocus:\n  task: "TASK-0001"\n' > "$PROJ/SNAPSHOT.yaml"
printf 'template:\n  replace_me: true\n' > "$PLACE/SNAPSHOT.yaml"
# payload <session> <prompt> <file> <tool> <old or content> <new> [extra json]
payload() {
  python3 - "$@" <<'PY'
import json, sys
session, prompt, path, tool, a, b = sys.argv[1:7]
ti = {"file_path": path}
ti.update({"content": a} if tool == "Write" else {"old_string": a, "new_string": b})
o = {"session_id": session, "prompt_id": prompt, "tool_name": tool, "tool_input": ti, "hook_event_name": "PreToolUse"}
if len(sys.argv) > 7:
    o.update(json.loads(sys.argv[7]))
print(json.dumps(o))
PY
}
# hookrun [hooks-dir]: the warning on the payload from stdin, in $PROJ.
hookrun() { env -u PROJECT_OS_MAIN_EDITS TMPDIR="$EDITS" CLAUDE_PROJECT_DIR="$PROJ" ${SET:+"$SET"} bash "${1:-$HOOKS}/main-edit-warning.sh"; }
# edit_call <session> <prompt> [file] [extra json]: a one-line Edit.
edit_call() { payload "$1" "$2" "${3:-$PROJ/src/a.py}" Edit a b ${4:+"$4"} | hookrun; }
# lines <n>: n lines of text.
lines_of() { seq 1 "$1"; }
# calls <session> <prompt> <n> [file] [extra json]: the output of n edit calls.
calls() { local i; for i in $(seq 1 "$3"); do edit_call "$1" "$2" "${4:-}" "${5:-}"; done; }

out="$(calls m1 p1 3)"; check "edit warning: silent for the first three edit calls" test -z "$out"
out="$(edit_call m1 p1)"
check "edit warning: speaks at the fourth" grep -qF "code edits by the main session in this turn: 4." <<<"$out"
check "edit warning: says to hand over to a background implementer and end the turn" \
  bash -c 'grep -qF "background '"'"'implementer'"'"' with the task note" <<<"$0" && grep -qF "end your turn" <<<"$0" && grep -qF "nearly finished" <<<"$0"' "$out"
check "edit warning: is PreToolUse additionalContext with no permissionDecision" python3 - "$out" <<'PY'
import json, sys
o = json.loads(sys.argv[1])
h = o["hookSpecificOutput"]
sys.exit(0 if sorted(o) == ["hookSpecificOutput"] and sorted(h) == ["additionalContext", "hookEventName"] and h["hookEventName"] == "PreToolUse" else 1)
PY
out="$(calls m1 p1 4)"; check "edit warning: once per turn, the fifth and later are silent" test -z "$out"
out="$(calls m1 p2 3)"; check "edit warning: a new prompt_id starts the count again" test -z "$out"
out="$(edit_call m1 p2)"; check "edit warning: and warns again at its fourth" grep -qF "in this turn: 4." <<<"$out"
out="$(calls m2 p1 6 "" '{"agent_id":"a1"}')"; check "edit warning: a sub-agent's edits are silent" test -z "$out"
out="$(calls m2 p1 3)"; check "edit warning: and were not counted" test -z "$out"
out="$(calls m3 p1 6 "$PROJ/docs/x.md")"; check "edit warning: an exempt path is silent" test -z "$out"
out="$(calls m3 p1 6 "$PROJ/SNAPSHOT.yaml")"; check "edit warning: SNAPSHOT.yaml is silent" test -z "$out"
out="$(calls m3 p1 6 "$OUTSIDE/a.py")"; check "edit warning: a file outside every project-os repo is silent" test -z "$out"
out="$(calls m3 p1 6 "$PLACE/a.py")"; check "edit warning: a template placeholder repo is silent" test -z "$out"
out="$(calls m3 p1 3)"; check "edit warning: none of those were counted" test -z "$out"
out="$(calls m4 p1 4 "" '{"tool_use_id":"repl_0000-1"}')"
check "edit warning: edits inside a Code Mode script count" grep -qF "in this turn: 4." <<<"$out"
out="$(payload m5 p1 "$PROJ/src/a.py" Write "$(lines_of 80)" "" | hookrun)"
check "edit warning: a Write of 80 lines is small" test -z "$out"
out="$(payload m6 p1 "$PROJ/src/a.py" Write "$(lines_of 81)" "" | hookrun)"
check "edit warning: a Write of 81 lines warns at the first call" grep -qF "in this turn: 1." <<<"$out"
out="$(payload m7 p1 "$PROJ/src/a.py" Edit "$(lines_of 40)" "$(lines_of 40)" | hookrun)"
check "edit warning: an Edit of 40 old and 40 new lines is small" test -z "$out"
out="$(payload m8 p1 "$PROJ/src/a.py" Edit "$(lines_of 41)" "$(lines_of 40)" | hookrun)"
check "edit warning: old and new text count together" grep -qF "in this turn: 1." <<<"$out"
out="$(payload m9 p1 "$PROJ/src/a.py" Write "$(for i in $(seq 1 100); do printf '%s' 'print("\n") '; done)" "" | hookrun)"
check "edit warning: a literal backslash-n in the code is not a new line" test -z "$out"
out="$(payload m10 p1 "$PROJ/src/a.py" Write 'uses "agent_id" here' "" | { calls m10 p1 3 >/dev/null; hookrun; })"
check "edit warning: text quoting \"agent_id\" is not a sub-agent's call" grep -qF "in this turn: 4." <<<"$out"
out="$(SET=PROJECT_OS_MAIN_EDITS=0 calls z1 p1 8)"; check "edit warning: PROJECT_OS_MAIN_EDITS=0 turns it off" test -z "$out"
out="$(payload z2 p1 "$PROJ/src/a.py" Write "$(lines_of 200)" "" | SET=PROJECT_OS_MAIN_EDITS=0 hookrun)"
check "edit warning: =0 turns off the line limit too" test -z "$out"
err="$(SET=PROJECT_OS_MAIN_EDITS=off calls z3 p1 8 2>&1)"; check "edit warning: a value that is not a number turns it off, quietly" test -z "$err"
out="$(SET=PROJECT_OS_MAIN_EDITS=1 calls z4 p1 1)"; check "edit warning: =1 is silent at the first call" test -z "$out"
out="$(SET=PROJECT_OS_MAIN_EDITS=1 edit_call z4 p1)"; check "edit warning: =1 speaks at the second" grep -qF "in this turn: 2." <<<"$out"
err="$(printf 'not json' | hookrun 2>&1)"; rc=$?
check "edit warning: bad input fails open" test "$rc" -eq 0 -a -z "$err"
out="$(python3 -c 'import json,sys; print(json.dumps({"session_id": "t1", "prompt_id": "p1", "tool_name": "Write", "tool_input": {"file_path": sys.argv[1], "content": "x\n" * 80}}))' "$PROJ/src/a.py" | hookrun)"
check "edit warning: 80 lines ending with a newline are still 80" test -z "$out"
mkdir -p "$TMP/nojq"; printf '#!/bin/sh\nexit 127\n' > "$TMP/nojq/jq"; chmod +x "$TMP/nojq/jq"
err="$(for i in 1 2 3 4 5; do payload j1 p1 "$PROJ/src/a.py" Edit a b | PATH="$TMP/nojq:$PATH" hookrun 2>&1; done)"
check "edit warning: a jq that does not run leaves it silent" test -z "$err"
err="$(payload w2 p1 "$PROJ/src/a.py" Write "$(lines_of 200)" "" | SET=TMPDIR="$TMP/no-such-dir" hookrun 2>&1)"
check "edit warning: unsaved state stays silent even for a long edit" test -z "$err"
for missing in session_id prompt_id; do
  err="$(for i in 1 2 3 4 5; do payload q1 p1 "$PROJ/src/a.py" Edit a b | python3 -c 'import json,sys; o=json.load(sys.stdin); del o[sys.argv[1]]; print(json.dumps(o))' "$missing" | hookrun 2>&1; done)"
  check "edit warning: input without $missing is silent" test -z "$err"
done
err="$(SET=TMPDIR="$TMP/no-such-dir" calls w1 p1 6 2>&1)"; rc=$?
check "edit warning: a state file it cannot write gives exit 0 and no output" test "$rc" -eq 0 -a -z "$err"
printf 'p1 junk 0\n' > "$EDITS/project-os-main-edits-c1"
err="$(calls c1 p1 1 2>&1)"; check "edit warning: a damaged state file starts again, quietly" test -z "$err"
out="$(calls c1 p1 3)"; check "edit warning: and counts from there" grep -qF "in this turn: 4." <<<"$out"
calls '../evil/id' p1 1 >/dev/null
check "edit warning: a session id is sanitised before it names a file" test -f "$EDITS/project-os-main-edits-.._evil_id"
# Built in Python: 1 MB of text is more than a command line can carry.
python3 -c 'import json,sys; print(json.dumps({"session_id": "big", "prompt_id": "p1", "tool_name": "Write", "tool_input": {"file_path": sys.argv[1], "content": ("x" * 99 + "\n") * 10500}}))' "$PROJ/src/a.py" > "$TMP/big.json"
check "edit warning: the large payload is over 1 MB" test "$(wc -c < "$TMP/big.json")" -gt 1000000
start=$(python3 -c 'import time; print(time.time())')
out="$(hookrun < "$TMP/big.json")"
took=$(python3 -c 'import sys,time; print("%.2f" % (time.time() - float(sys.argv[1])))' "$start")
check "edit warning: a 1 MB Write is judged in under 2 s (took ${took}s)" \
  bash -c 'grep -qF "in this turn: 1." <<<"$0" && python3 -c "import sys; sys.exit(0 if float(sys.argv[1]) < 2 else 1)" "$1"' "$out" "$took"

# HC-001 and HC-015 read one list of exempt paths. Without that file both allow.
gate() { printf '{"tool_input":{"file_path":"%s"}}' "$1" | CLAUDE_PROJECT_DIR="$PROJ" bash "${2:-$HOOKS}/document-first-gate.sh"; }
NOFOCUS="$TMP/nofocus"; mkdir -p "$NOFOCUS/docs"; printf 'focus:\n  task: ""\n' > "$NOFOCUS/SNAPSHOT.yaml"
check "gate: a code file with no focus is denied" grep -qF '"deny"' <<<"$(gate "$NOFOCUS/a.py")"
check "gate: an exempt path is allowed" test -z "$(gate "$NOFOCUS/docs/a.py")"
check "gate: a placeholder repo is allowed" test -z "$(gate "$PLACE/a.py")"
BARE="$TMP/barehooks"; cp -R "$HOOKS" "$BARE"; rm "$BARE/shared/code-path.sh"
NOSNAP="$TMP/nosnap"; mkdir -p "$NOSNAP"
err="$(cd "$NOSNAP" && printf '{"tool_input":{"file_path":"src/a.py"}}' | CLAUDE_PROJECT_DIR="$NOSNAP" bash "$HOOKS/document-first-gate.sh" 2>&1)"
check "gate: a relative path in a session without SNAPSHOT.yaml is allowed" test -z "$err"
err="$(gate "$NOFOCUS/a.py" "$BARE" 2>&1)"; check "gate: without shared/code-path.sh the edit is allowed" test -z "$err"
err="$(for i in 1 2 3 4 5; do payload s1 p1 "$PROJ/src/a.py" Edit a b | hookrun "$BARE" 2>&1; done)"
check "edit warning: without shared/code-path.sh it is silent" test -z "$err"

# -- --install-hooks adds the template's missing hooks to an existing key -------
# A hook added to hooks.json used to reach no repo that already had a hooks key:
# project-os's own settings never registered session-touch.sh. The "old"
# settings below are today's hooks.json without the two hand-over hooks, plus a
# hook and a matcher of the repo's own.
cat > "$TMP/merge.py" <<'PY'
import copy, json, subprocess, sys
from pathlib import Path
root, case, tmp = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
gen = root / "tools/scripts/generate-adapters.py"
template = json.loads((root / "tools/adapters/claude-code/hooks.json").read_text())["hooks"]
NEW = ("agent-model-pin.sh", "handover-reminder.sh")
CUSTOM_PRE = {"matcher": "Bash", "hooks": [{"type": "command", "command": "./my-own-check.sh", "timeout": 5}]}
CUSTOM_POST = {"type": "command", "command": "./my-own-logger.sh"}

def repo(name, settings):
    r = tmp / name
    (r / "tools/skills").mkdir(parents=True, exist_ok=True)
    (r / "tools/adapters/claude-code").mkdir(parents=True, exist_ok=True)
    (r / "tools/adapters/claude-code/hooks.json").write_bytes((root / "tools/adapters/claude-code/hooks.json").read_bytes())
    if settings is not None:
        (r / ".claude").mkdir(exist_ok=True)
        (r / ".claude/settings.json").write_text(json.dumps(settings, indent=2) + "\n")
    return r

def run(r, *args):
    p = subprocess.run([sys.executable, str(gen), "--repo-root", str(r), "--install-hooks", *args], capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr
    return p.stdout

def old_hooks():
    old = copy.deepcopy(template)
    for event in old:
        for g in old[event]:
            g["hooks"] = [h for h in g["hooks"] if not h["command"].endswith(tuple(n + '"' for n in NEW))]
        old[event] = [g for g in old[event] if g["hooks"]]
    old["PreToolUse"].append(copy.deepcopy(CUSTOM_PRE))
    next(g for g in old["PostToolUse"] if "matcher" not in g)["hooks"].append(dict(CUSTOM_POST))
    return old

def triples(h):
    return sorted((e, g.get("matcher", ""), x["command"]) for e in h for g in h[e] for x in g["hooks"])

def settings(r):
    return json.loads((r / ".claude/settings.json").read_text())

if case == "adds-two":
    old = old_hooks()
    r = repo("old", {"model": "opus", "hooks": old})
    out = run(r)
    new = settings(r)["hooks"]
    added = set(triples(new)) - set(triples(old))
    assert set(triples(old)) <= set(triples(new)), "something was removed"
    assert len(triples(new)) == len(triples(old)) + 2, triples(new)
    names = sorted((e, m, c.rsplit("/", 1)[-1].strip('"')) for e, m, c in added)
    assert names == [("PostToolUse", "", "handover-reminder.sh"), ("PreToolUse", "Agent|Task", "agent-model-pin.sh")], names
    assert "added 2 template hooks to .claude/settings.json: PreToolUse agent-model-pin.sh, PostToolUse handover-reminder.sh" in out, out
    assert settings(r)["model"] == "opus"
elif case == "custom-survives":
    old = old_hooks()
    r = repo("custom", {"hooks": old})
    run(r)
    new = settings(r)["hooks"]
    assert new["PreToolUse"][:len(old["PreToolUse"])] == old["PreToolUse"], "PreToolUse entries changed or moved"
    assert CUSTOM_PRE in new["PreToolUse"]
    post = next(g for g in new["PostToolUse"] if "matcher" not in g)
    assert post["hooks"][:-1] == next(g for g in old["PostToolUse"] if "matcher" not in g)["hooks"], "no-matcher entry reordered"
    assert CUSTOM_POST in post["hooks"]
    for event in old:
        assert len(new[event]) >= len(old[event])
elif case == "second-run":
    r = repo("again", {"hooks": old_hooks()})
    run(r)
    before = (r / ".claude/settings.json").read_bytes()
    out = run(r)
    assert (r / ".claude/settings.json").read_bytes() == before
    assert "already has every template hook" in out, out
elif case == "no-hooks-key":
    r = repo("nokey", {"model": "opus"})
    run(r)
    s = settings(r)
    assert s["hooks"] == template and s["model"] == "opus"
elif case == "no-file":
    r = repo("nofile", None)
    out = run(r)
    assert (r / ".claude/settings.json").read_bytes() == (r / "tools/adapters/claude-code/hooks.json").read_bytes()
    assert "created .claude/settings.json" in out
elif case == "force":
    r = repo("force", {"model": "opus", "hooks": old_hooks()})
    run(r, "--force-hooks")
    assert settings(r)["hooks"] == template
elif case == "codex-adds":
    r = repo("codex", None)
    (r / "tools/adapters/codex").mkdir(parents=True)
    (r / "tools/adapters/codex/hooks.json").write_bytes((root / "tools/adapters/codex/hooks.json").read_bytes())
    ctemplate = json.loads((r / "tools/adapters/codex/hooks.json").read_text())["hooks"]
    mine = {"type": "command", "command": "./mine.sh"}
    (r / ".codex").mkdir()
    (r / ".codex/hooks.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [mine]}]}}))
    out = run(r)
    got = json.loads((r / ".codex/hooks.json").read_text())["hooks"]
    assert mine in got["Stop"][0]["hooks"], got
    assert set(triples(ctemplate)) <= set(triples(got)), "a template hook is missing"
    assert "to .codex/hooks.json" in out, out
    before = (r / ".codex/hooks.json").read_bytes()
    run(r)
    assert (r / ".codex/hooks.json").read_bytes() == before
else:
    sys.exit("unknown case " + case)
PY
merge() { python3 "$TMP/merge.py" "$ROOT" "$1" "$TMP"; }
check "install-hooks: old template settings gain exactly the two new hooks" merge adds-two
check "install-hooks: a custom hook and a custom matcher survive in place" merge custom-survives
check "install-hooks: a second run changes nothing" merge second-run
check "install-hooks: settings with no hooks key get the template's, as before" merge no-hooks-key
check "install-hooks: a repo with no settings file gets hooks.json, as before" merge no-file
check "install-hooks: --force-hooks still replaces the key" merge force
check "install-hooks: an existing .codex/hooks.json gains the missing template hooks, once" merge codex-adds

echo "test-handover: $n assertions, $failures failure(s)"
[[ "$failures" -eq 0 ]]
