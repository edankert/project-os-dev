#!/usr/bin/env bash
# The pre-push run (project-os-dev FEAT-0043, TASK-0217 to TASK-0219; TST-0052):
# the declared suites in place of the notes' commands, the budget, needs:
# skipping, exit 75, and env-guard.py. Fixture repos whose commands leave a
# marker file when they run. RUNNER=<path> runs the assertions against another
# copy of the runner. Exit 0 = all hold.
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUNNER="${RUNNER:-$HERE/run-tests.py}"
GUARD="$HERE/env-guard.py"
STATUS="$HERE/test-status.py"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
assertions=0; failures=0
check() { assertions=$((assertions + 1)); if [[ -z "$2" || "$2" -ne 0 ]]; then failures=$((failures + 1)); echo "  FAIL $1${3:+: $3}"; fi; }
unset CI PROJECT_OS_TEST_RUN_ROOT PROJECT_OS_TEST_PROGRESS PROJECT_OS_PREPUSH_BUDGET PROJECT_OS_ALLOW_UNRUNNABLE GITHUB_SHA GITHUB_REF_NAME GITHUB_HEAD_REF
export PROJECT_OS_TEST_KILL_GRACE=1

repo() { # repo <dir> [snapshot text]: an empty project-os repo under git
  mkdir -p "$1/docs/tests"; printf 'version: 1\n%s' "${2:-}" > "$1/SNAPSHOT.yaml"
  (cd "$1" && git init -q && git add . && git -c user.email=t@t -c user.name=t commit -q -m init)
}
note() { # note <dir> <TST-id> <command> [extra frontmatter lines]
  printf -- '---\nid: %s\nstatus: active\ncommand: "%s"\n%s---\n# %s\n' "$2" "$3" "${4:-}" "$2" > "$1/docs/tests/$2-T.md"
}
json() { # json <file> <python expression over d>
  python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(eval(sys.argv[2]))' "$1" "$2" 2>/dev/null
}
entry() { # entry <dir> <index> <key>: one command's field in the latest run
  json "$1/.project-os/runs/latest.json" "d['commands'][$2]['$3']"
}

# --- declared suites replace the notes' commands -------------------------------
R="$TMP/suites"
repo "$R" 'prepush:
  suite_commands:
    - "touch suite-one.ran"
    - '"'"'touch "suite two.ran"'"'"'
  budget_minutes: 5
'
note "$R" TST-0001 "touch note.ran"
note "$R" TST-0002 "touch note.ran"
out="$(python3 "$RUNNER" --repo-root "$R" --pre-push 2>&1)"; code=$?
check "a pre-push run of passing suites exits 0" "$([[ $code -eq 0 ]]; echo $?)" "$code: $out"
check "the first suite ran" "$([[ -f "$R/suite-one.ran" ]]; echo $?)"
check "the second suite ran, its quotes kept" "$([[ -f "$R/suite two.ran" ]]; echo $?)"
check "no note's own command ran" "$([[ ! -f "$R/note.ran" ]]; echo $?)"
check "the run has one entry per suite" "$([[ "$(json "$R/.project-os/runs/latest.json" "len(d['commands'])")" == 2 ]]; echo $?)"
check "a suite's entry is labelled, not named after a note" "$([[ "$(entry "$R" 0 label)" == "suite 1" && "$(entry "$R" 0 tests)" == "[]" ]]; echo $?)"
check "the source is pre-push" "$([[ "$(json "$R/.project-os/runs/latest.json" "d['source']")" == pre-push ]]; echo $?)"
check "the header names the suites and the budget" "$(grep -q 'pre-push: 2 declared suite command(s), in place of 2 test note(s); budget 5 min' <<<"$out"; echo $?)" "$out"
rm -f "$R/note.ran"
python3 "$RUNNER" --repo-root "$R" >/dev/null 2>&1
check "a plain run ignores prepush: and runs the notes' command" "$([[ -f "$R/note.ran" ]]; echo $?)"

R="$TMP/suite-fails"
repo "$R" 'prepush:
  suite_commands: ["echo suite broke; exit 4"]
'
note "$R" TST-0001 "true"
out="$(python3 "$RUNNER" --repo-root "$R" --pre-push 2>&1)"; code=$?
check "a failing suite refuses the push" "$([[ $code -eq 1 ]]; echo $?)" "$code: $out"
check "and its output is printed" "$(grep -q 'suite broke' <<<"$out"; echo $?)" "$out"

python3 "$RUNNER" --repo-root "$R" --pre-push --ci >/dev/null 2>&1; code=$?
check "--ci with --pre-push is refused" "$([[ $code -eq 2 ]]; echo $?)" "$code"

# --- the budget ------------------------------------------------------------------
R="$TMP/budget"; repo "$R"
note "$R" TST-0001 "sleep 1"
note "$R" TST-0002 "sleep 30"
note "$R" TST-0003 "touch late.ran"
start=$(date +%s)
out="$(PROJECT_OS_PREPUSH_BUDGET=0.05 python3 "$RUNNER" --repo-root "$R" --pre-push 2>&1)"; code=$?
took=$(( $(date +%s) - start ))
check "a run cut by the budget does not refuse the push" "$([[ $code -eq 0 ]]; echo $?)" "$code: $out"
check "it ends near the budget (3 s) plus the grace period, not at the 30 s command" "$([[ $took -lt 12 ]]; echo $?)" "${took}s"
check "the first command passed" "$([[ "$(entry "$R" 0 state)" == passing ]]; echo $?)"
check "the command the budget stopped is timed_out, with the budget as the reason" \
  "$([[ "$(entry "$R" 1 state)" == timed_out && "$(entry "$R" 1 reason)" == "the pre-push budget of 0.05 min ran out" ]]; echo $?)" "$(entry "$R" 1 reason)"
check "the command after it is skipped and did not run" \
  "$([[ "$(entry "$R" 2 state)" == skipped && ! -f "$R/late.ran" ]]; echo $?)" "$(entry "$R" 2 state)"
check "the run finishes as passing" "$([[ "$(json "$R/.project-os/runs/latest.json" "d['state']")" == passing ]]; echo $?)"
check "the summary counts the skipped command and says CI runs it" \
  "$(grep -q 'skipped=1' <<<"$out" && grep -q 'CI runs them after the push' <<<"$out"; echo $?)" "$out"
view="$(python3 "$STATUS" --repo-root "$R" --once 2>&1)"
check "test-status.py lists the skipped command with its reason" \
  "$(grep -q '– TST-0003 skipped  the pre-push budget of 0.05 min ran out' <<<"$view"; echo $?)" "$view"

R="$TMP/budget-snapshot"
repo "$R" 'prepush:
  budget_minutes: 0.02
'
note "$R" TST-0001 "sleep 30"
start=$(date +%s)
python3 "$RUNNER" --repo-root "$R" --pre-push >/dev/null 2>&1; code=$?
took=$(( $(date +%s) - start ))
check "prepush.budget_minutes in SNAPSHOT.yaml sets the budget" "$([[ $code -eq 0 && $took -lt 10 ]]; echo $?)" "$code, ${took}s"

R="$TMP/budget-fail"; repo "$R"
note "$R" TST-0001 "exit 2"
note "$R" TST-0002 "sleep 30"
PROJECT_OS_PREPUSH_BUDGET=0.03 python3 "$RUNNER" --repo-root "$R" --pre-push >/dev/null 2>&1; code=$?
check "a failure before the budget ran out still refuses the push" "$([[ $code -eq 1 ]]; echo $?)" "$code"

# --- needs: --------------------------------------------------------------------------
R="$TMP/needs"; repo "$R"
note "$R" TST-0001 "touch web.ran" 'needs: [network]   # reads the live website
'
note "$R" TST-0002 "touch shared.ran" 'needs:
  - network
'
note "$R" TST-0003 "touch shared.ran"
note "$R" TST-0004 "touch sim.ran" 'needs: [simulator]
'
out="$(python3 "$RUNNER" --repo-root "$R" --pre-push 2>&1)"; code=$?
check "a pre-push run with a skipped network check exits 0" "$([[ $code -eq 0 ]]; echo $?)" "$code: $out"
check "the network check did not run (needs: with a comment after it)" "$([[ ! -f "$R/web.ran" ]]; echo $?)"
check "it is skipped with the reason 'needs network'" \
  "$([[ "$(entry "$R" 0 state)" == skipped && "$(entry "$R" 0 reason)" == "needs network" ]]; echo $?)" "$(entry "$R" 0 reason)"
check "a command shared with a note that needs nothing still runs (needs: as a block list)" "$([[ -f "$R/shared.ran" ]]; echo $?)"
check "a need that is not skipped by default still runs" "$([[ -f "$R/sim.ran" ]]; echo $?)"
python3 "$RUNNER" --repo-root "$R" >/dev/null 2>&1
check "a plain run ignores needs: and runs the network check" "$([[ -f "$R/web.ran" ]]; echo $?)"

R="$TMP/needs-config"
repo "$R" 'prepush:
  skip_needs: [simulator]
'
note "$R" TST-0001 "touch web.ran" 'needs: [network]
'
note "$R" TST-0002 "touch sim.ran" 'needs: [simulator]
'
python3 "$RUNNER" --repo-root "$R" --pre-push >/dev/null 2>&1
check "prepush.skip_needs replaces the default: the network check runs" "$([[ -f "$R/web.ran" ]]; echo $?)"
check "and the simulator check is skipped" "$([[ ! -f "$R/sim.ran" ]]; echo $?)"

R="$TMP/needs-validate"; repo "$R"
printf -- '---\ntype: "[[test]]"\nid: TST-0001\nstatus: active\nlevel: unit\ncommand: "true"\nneeds: [netwrok, network]\n---\n# T\n' > "$R/docs/tests/TST-0001-T.md"
out="$(python3 "$HERE/validate-docs.py" --repo-root "$R" 2>&1)"
check "validate-docs reports a needs: value TAXONOMY.md does not list" "$(grep -q 'TEST-NEEDS.*needs: netwrok,' <<<"$out"; echo $?)" "$out"
sed -i.bak 's/netwrok, //' "$R/docs/tests/TST-0001-T.md"
out="$(python3 "$HERE/validate-docs.py" --repo-root "$R" 2>&1)"
check "and says nothing about a listed one" "$(! grep -q 'TEST-NEEDS' <<<"$out"; echo $?)" "$out"

# --- exit 75 ---------------------------------------------------------------------------
R="$TMP/tempfail"; repo "$R"
note "$R" TST-0001 "echo simulator gone; exit 75"
out="$(python3 "$RUNNER" --repo-root "$R" 2>&1)"; code=$?
check "exit 75 is unrunnable, not failing, in a plain local run" \
  "$([[ $code -eq 0 && "$(entry "$R" 0 state)" == unrunnable ]]; echo $?)" "$code: $out"
check "its reason says the environment was not usable" \
  "$(grep -q 'the environment was not usable (exit 75): simulator gone' <<<"$(entry "$R" 0 reason)"; echo $?)" "$(entry "$R" 0 reason)"
python3 "$RUNNER" --repo-root "$R" --pre-push >/dev/null 2>&1; code=$?
check "exit 75 does not refuse a push" "$([[ $code -eq 0 ]]; echo $?)" "$code"
CI=1 python3 "$RUNNER" --repo-root "$R" >/dev/null 2>&1; code=$?
check "in CI, exit 75 has no verdict and fails the run, as any unrunnable test does" "$([[ $code -eq 1 ]]; echo $?)" "$code"

# --- env-guard.py ------------------------------------------------------------------------
out="$(python3 "$GUARD" --preset xcodebuild -- sh -c 'echo "Testing failed:"; echo "	App (5130) encountered an error (Early unexpected exit. (Underlying Error: Test crashed with signal term before establishing connection.))"; exit 65' 2>&1)"; code=$?
check "env-guard turns xcodebuild's crash before connecting into 75" "$([[ $code -eq 75 ]]; echo $?)" "$code"
check "and passes the command's output through" "$(grep -q 'Testing failed:' <<<"$out"; echo $?)" "$out"
python3 "$GUARD" --preset xcodebuild -- sh -c 'echo "XCTAssertEqual failed: (1) is not equal to (2)"; exit 65' >/dev/null 2>&1; code=$?
check "a test's own failure keeps its exit code" "$([[ $code -eq 65 ]]; echo $?)" "$code"
python3 "$GUARD" --preset xcodebuild -- sh -c 'echo "retrying: before establishing connection"; exit 0' >/dev/null 2>&1; code=$?
check "a passing command passes even when a pattern matched" "$([[ $code -eq 0 ]]; echo $?)" "$code"
python3 "$GUARD" --preset android-device -- "echo 'com.android.builder.testing.api.DeviceException: No connected devices!' && exit 1" >/dev/null 2>&1; code=$?
check "one argument with spaces runs through the shell, and the android-device preset matches" "$([[ $code -eq 75 ]]; echo $?)" "$code"
python3 "$GUARD" --match 'licen[cs]e server' -- sh -c 'echo "License server unreachable"; exit 9' >/dev/null 2>&1; code=$?
check "--match adds a pattern, matched without regard to case" "$([[ $code -eq 75 ]]; echo $?)" "$code"
python3 "$GUARD" -- true >/dev/null 2>&1; code=$?
check "env-guard with no pattern is refused" "$([[ $code -eq 2 ]]; echo $?)" "$code"

R="$TMP/guarded"; repo "$R"
note "$R" TST-0001 "python3 $GUARD --preset xcodebuild -- sh -c 'echo Unable to boot the Simulator; exit 70'"
python3 "$RUNNER" --repo-root "$R" --pre-push >/dev/null 2>&1; code=$?
check "a guarded command whose simulator would not boot does not refuse the push" \
  "$([[ $code -eq 0 && "$(entry "$R" 0 state)" == unrunnable ]]; echo $?)" "$code $(entry "$R" 0 state)"

# --- the hook ----------------------------------------------------------------------------
check "the pre-push hook calls the runner's pre-push run" "$(grep -q -- '--pre-push' "$HERE/hooks/pre-push"; echo $?)"

# The hook checks the commit's docs first (project-os-dev TASK-0226). The
# fixture's validate-docs.sh stands in for the real one: it passes unless asked
# for anything but --as-committed, or a file named BROKEN sits at the repo root.
R="$TMP/hook"; mkdir -p "$R/tools/scripts"
printf '#!/usr/bin/env bash\n[[ "$*" == *--as-committed* ]] || exit 9\necho stub-validator-ran\n[[ ! -f "$(dirname "$0")/../../BROKEN" ]]\n' > "$R/tools/scripts/validate-docs.sh"
(cd "$R" && git init -q && git add . && git -c user.email=t@t -c user.name=t commit -q -m init)
out="$(cd "$R" && bash "$HERE/hooks/pre-push" 2>&1)"; code=$?
check "the hook lets a push go when the commit passes the docs checks" "$([[ $code -eq 0 ]]; echo $?)" "$code: $out"
check "and says the docs checks passed" "$(grep -q 'passes the docs checks' <<<"$out"; echo $?)" "$out"
touch "$R/BROKEN"
out="$(cd "$R" && bash "$HERE/hooks/pre-push" 2>&1)"; code=$?
check "the hook refuses a push when the commit fails the docs checks" "$([[ $code -eq 1 ]]; echo $?)" "$code: $out"
check "and prints what the checks said" "$(grep -q 'stub-validator-ran' <<<"$out"; echo $?)" "$out"
out="$(cd "$R" && PROJECT_OS_SKIP_PREPUSH=1 bash "$HERE/hooks/pre-push" 2>&1)"; code=$?
check "PROJECT_OS_SKIP_PREPUSH skips the tests, not the docs checks" "$([[ $code -eq 1 ]]; echo $?)" "$code: $out"

echo "test-prepush: $assertions assertions, $failures failed"
[[ $failures -eq 0 ]]
