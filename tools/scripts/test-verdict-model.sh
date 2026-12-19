#!/usr/bin/env bash
# TST-0008 (project-os-dev): an executable test records no verdict (ADR-0025).
#
# Four assertions against fixture repos under a tempdir:
#   1. a done task whose linked command: test sits at `active` passes the gate;
#   2. the same test at `passing` with last_run: draws COMMAND-VERDICT. Its
#      promotion date, 2026-12-02, has passed. With no old: list in
#      tools/GRANDFATHERED.yaml it warns and the validator exits 0; listed
#      there it still warns; with a list that does not name it, it is a new
#      finding and an error; under --release it is an error (ADR-0011,
#      TASK-0231, TASK-0234);
#   3. a manual test (no command:) at `ready` under a done task still fails the
#      gate, so the change loosened nothing for manual tests. One at `passing`
#      but stale warns, and only the release check fails it (TASK-0236);
#   4. run-tests.py leaves every note byte-identical, exits 1 when a command
#      fails, rejects --write, runs a repeated command: only once, under
#      --ci runs the declared ci.suite_command instead of every command, and
#      skips a retired test's command.
# Paths resolve from this script's location. Exit 0 = every assertion holds.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
VALIDATOR="$ROOT/tools/scripts/validate-docs.py"
RUNNER="$ROOT/tools/scripts/run-tests.py"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
assertions=0; failures=0
check() { assertions=$((assertions + 1)); if [[ "$2" -ne 0 ]]; then failures=$((failures + 1)); echo "  FAIL $1${3:+: $3}"; fi; }

# fixture <dir> <test frontmatter extra lines> [command-line]
fixture() {
  local d="$1" extra="$2" cmdline="${3-command: \"true\"}"
  mkdir -p "$d/docs/features/x/plan/tasks" "$d/docs/tests"
  cat > "$d/SNAPSHOT.yaml" <<YAML
version: 1
updated: "2026-09-03T00:00Z"
template:
  replace_me: false
counters:
  FEAT: 1
  TASK: 1
  TST: 1
focus:
  task: ""
  feature: ""
  phase: ""
  issue: ""
items:
  features:
    FEAT-0001:
      file: docs/features/x/FEAT-0001-X.md
      title: "X"
      status: done
      owner: user:fixture
      tasks: [TASK-0001]
  tasks:
    TASK-0001:
      file: docs/features/x/plan/tasks/TASK-0001-X.md
      title: "X"
      status: done
      owner: user:fixture
      parent: FEAT-0001
      tests: [TST-0001]
  tests:
    TST-0001:
      file: docs/tests/TST-0001-X.md
      title: "X"
      status: STATUS_PLACEHOLDER
      owner: user:fixture
      scope: system
      level: unit
YAML
  cat > "$d/docs/features/x/FEAT-0001-X.md" <<'MD'
---
type: "[[feature]]"
id: FEAT-0001
title: "X"
status: done
owner: user:fixture
tasks: ["[[TASK-0001]]"]
acceptance_exception: "fixture"
---

# X
MD
  cat > "$d/docs/features/x/plan/tasks/TASK-0001-X.md" <<'MD'
---
type: "[[task]]"
id: TASK-0001
title: "X"
status: done
owner: user:fixture
parent: "[[FEAT-0001]]"
tests: ["[[TST-0001]]"]
---

# X
MD
  {
    printf -- '---\ntype: "[[test]]"\nid: TST-0001\ntitle: "X"\nowner: user:fixture\nscope: system\nlevel: unit\n%s\n%s\n---\n\n# X\n' "$cmdline" "$extra"
  } > "$d/docs/tests/TST-0001-X.md"
  local st; st=$(grep -m1 '^status:' "$d/docs/tests/TST-0001-X.md" | sed 's/status: *//')
  sed -i.bak "s/STATUS_PLACEHOLDER/$st/" "$d/SNAPSHOT.yaml"; rm -f "$d/SNAPSHOT.yaml.bak"
}
validate() { python3 "$VALIDATOR" --repo-root "$1" 2>&1; }

# 1. command: test at active under a done task: the gate is satisfied by CI
fixture "$TMP/active" $'status: active'
out="$(validate "$TMP/active")"; code=$?
check "a done task with a command: test at active passes the gate" "$code" "$(printf '%s' "$out" | grep ERROR | head -2 | tr '\n' ' ')"
check "no VERIFY error names the command: test" "$(printf '%s' "$out" | grep -q 'VERIFY\].*TST-0001'; [[ $? -ne 0 ]]; echo $?)"

# 1b. the same, at level: acceptance: automated by its command:, so no mark is owed
fixture "$TMP/acceptance" $'status: active'
sed -i.bak 's/^level: unit$/level: acceptance/' "$TMP/acceptance/docs/tests/TST-0001-X.md" "$TMP/acceptance/SNAPSHOT.yaml"; rm -f "$TMP/acceptance"/*.bak "$TMP/acceptance"/docs/tests/*.bak
out="$(validate "$TMP/acceptance")"; code=$?
check "an acceptance-level command: test at active owes no mark" "$(printf '%s' "$out" | grep -q 'VERIFY-ACCEPTANCE'; [[ $? -ne 0 ]]; echo $?)" "$(printf '%s' "$out" | grep VERIFY | head -1)"

# 2. the same test stamped passing with last_run: COMMAND-VERDICT, whose date
# of 2026-12-02 has passed. With no old: list a date alone refuses no commit, so
# it warns and the validator exits 0; the release check makes it an error
# (project-os-dev TASK-0230, TASK-0231). Once the list exists, a finding on it
# warns and one missing from it is an error (TASK-0234).
# A test at passing carries its review (REVIEW, an error since 2026-10-23, ADR-0011).
fixture "$TMP/stamped" $'status: passing\nlast_run: "2026-09-03T00:00Z"\nexit_code: 0\nreviewed_by: user:edwin\nreview_verdict: approved'
out="$(validate "$TMP/stamped")"; code=$?
check "a stamped command: test draws COMMAND-VERDICT" "$(printf '%s' "$out" | grep -q 'COMMAND-VERDICT'; echo $?)" "$(printf '%s' "$out" | tail -2 | tr '\n' ' ')"
check "COMMAND-VERDICT past its date is a warning at a commit" "$(printf '%s' "$out" | grep -q 'WARN.*COMMAND-VERDICT'; echo $?)"
check "the stamped fixture still exits 0" "$code"
out="$(python3 "$VALIDATOR" --repo-root "$TMP/stamped" --release 2>&1)"; code=$?
check "under --release, COMMAND-VERDICT past its date is an error" "$(printf '%s' "$out" | grep -q 'ERROR.*COMMAND-VERDICT'; echo $?)"
check "and the release check fails" "$([[ $code -ne 0 ]]; echo $?)"
mkdir -p "$TMP/stamped/tools"
printf 'old:\n  COMMAND-VERDICT:\n    - "TST-0001"\n' > "$TMP/stamped/tools/GRANDFATHERED.yaml"
out="$(validate "$TMP/stamped")"; code=$?
check "a COMMAND-VERDICT finding on the old: list warns" "$(printf '%s' "$out" | grep -q 'WARN.*COMMAND-VERDICT'; echo $?)"
check "and the validator exits 0" "$code"
printf 'old:\n  COMMAND-VERDICT: []\n' > "$TMP/stamped/tools/GRANDFATHERED.yaml"
out="$(validate "$TMP/stamped")"; code=$?
check "a COMMAND-VERDICT finding missing from the old: list is an error" "$(printf '%s' "$out" | grep -q 'ERROR.*COMMAND-VERDICT'; echo $?)"
check "and the validator fails" "$([[ $code -ne 0 ]]; echo $?)"
rm -f "$TMP/stamped/tools/GRANDFATHERED.yaml"

# 3. a manual test at ready under a done task still fails the gate
fixture "$TMP/manual" $'status: ready' 'entrypoint: ""'
out="$(validate "$TMP/manual")"; code=$?
check "a manual test at ready under a done task still fails the gate" "$([[ $code -ne 0 ]]; echo $?)"
check "the failure is the VERIFY gate" "$(printf '%s' "$out" | grep -q 'VERIFY\].*TST-0001'; echo $?)" "$(printf '%s' "$out" | grep ERROR | head -2 | tr '\n' ' ')"
# 3b. the template's default is `command: ""`; an empty command is no command
# (a skip keyed on the key's presence passed 12 of 12: review finding 3)
fixture "$TMP/manual-empty" $'status: ready' 'command: ""'
out="$(validate "$TMP/manual-empty")"; code=$?
check "an empty command: is a manual test; at ready it still fails the gate" "$( { [[ $code -ne 0 ]] && printf '%s' "$out" | grep -q 'VERIFY\].*TST-0001'; }; echo $?)"
# 3c. a manual test at passing with a fresh last_verified: passes the gate
fixture "$TMP/manual-fresh" "status: passing
last_verified: \"$(date -u +%Y-%m-%d)\"
kind: manual
reviewed_by: user:edwin
review_verdict: approved" 'entrypoint: ""'
out="$(validate "$TMP/manual-fresh")"; code=$?
check "a manual test at passing with a fresh last_verified passes the gate" "$code" "$(printf '%s' "$out" | grep ERROR | head -1)"
# 3d. a manual test at passing but stale: only a date passed, so at a commit,
# a push and in CI it warns and the validator exits 0; the release check makes
# it an error (project-os-dev TASK-0236). Its last_verified is set 91 days
# before today, one day past the default 90-day window.
stale_day="$(python3 -c 'import datetime; print(datetime.date.today() - datetime.timedelta(days=91))')"
fixture "$TMP/manual-stale" "status: passing
last_verified: \"$stale_day\"
kind: manual
reviewed_by: user:edwin
review_verdict: approved" 'entrypoint: ""'
out="$(validate "$TMP/manual-stale")"; code=$?
check "a stale manual test is a VERIFY warning at a commit" "$(printf '%s' "$out" | grep -q '^WARN.*VERIFY\].*TST-0001 is passing yet stale'; echo $?)" "$(printf '%s' "$out" | grep -i stale | head -1)"
check "and no error names it" "$(printf '%s' "$out" | grep -q '^ERROR.*stale'; [[ $? -ne 0 ]]; echo $?)" "$(printf '%s' "$out" | grep '^ERROR' | head -1)"
check "and the validator exits 0" "$code" "$(printf '%s' "$out" | grep '^ERROR' | head -2 | tr '\n' ' ')"
out="$(python3 "$VALIDATOR" --repo-root "$TMP/manual-stale" --release 2>&1)"; code=$?
check "under --release a stale manual test is a VERIFY error" "$(printf '%s' "$out" | grep -q '^ERROR.*VERIFY\].*TST-0001 is passing yet stale'; echo $?)" "$(printf '%s' "$out" | grep -i stale | head -1)"
check "and the release check fails" "$([[ $code -ne 0 ]]; echo $?)"

# 4. the runner writes nothing and exits 1 on a failure
fixture "$TMP/run" $'status: active' 'command: "false"'
before="$(cat "$TMP/run/docs/tests/TST-0001-X.md")"
python3 "$RUNNER" --repo-root "$TMP/run" >/dev/null 2>&1; code=$?
check "the runner exits 1 when a command fails" "$([[ $code -eq 1 ]]; echo $?)" "exit $code"
check "the runner leaves the note byte-identical" "$([[ "$before" == "$(cat "$TMP/run/docs/tests/TST-0001-X.md")" ]]; echo $?)"
python3 "$RUNNER" --repo-root "$TMP/run" --write >/dev/null 2>&1; code=$?
check "the runner rejects --write" "$([[ $code -eq 2 ]]; echo $?)" "exit $code"
# Structural, not behavioural, and it is the one guard the cockpit's own pytest
# file had that this harness lacked (project-os-dev ISS-0075). A dead `fm_set`
# left in a script that must not write is one edit away from writing again, and
# no behavioural test would notice it come back.
check "the runner carries no way to write frontmatter" \
  "$( ! grep -qE 'fm_set|write_text' "$RUNNER"; echo $?)"
fixture "$TMP/run-ok" $'status: active' 'command: "true"'
before="$(cat "$TMP/run-ok/docs/tests/TST-0001-X.md")"
python3 "$RUNNER" --repo-root "$TMP/run-ok" >/dev/null 2>&1; code=$?
check "the runner exits 0 when every command passes" "$code"
check "the runner leaves a passing test's note byte-identical too" "$([[ "$before" == "$(cat "$TMP/run-ok/docs/tests/TST-0001-X.md")" ]]; echo $?)"
# 4b. in CI an unrunnable command is a red build, because nothing else will
# notice (review finding 4); locally it stays an environment gap
fixture "$TMP/run-missing" $'status: active' 'command: "bash ../nonexistent/x.sh"'
CI=1 python3 "$RUNNER" --repo-root "$TMP/run-missing" >/dev/null 2>&1; code=$?
check "in CI an unrunnable test fails the run" "$([[ $code -eq 1 ]]; echo $?)" "exit $code"
env -u CI python3 "$RUNNER" --repo-root "$TMP/run-missing" >/dev/null 2>&1; code=$?
check "locally an unrunnable test is an environment gap" "$code" "exit $code"

# 4c. two notes carrying the same command: run it once and share the outcome.
# A suite-wide command belongs on every test it verifies, and running it again
# cannot reach a different verdict; nine repos ran one Gradle suite 29 times.
fixture "$TMP/run-dup" $'status: active' 'command: "true"'
cp "$TMP/run-dup/docs/tests/TST-0001-X.md" "$TMP/run-dup/docs/tests/TST-0002-Y.md"
sed -i.bak 's/TST-0001/TST-0002/g' "$TMP/run-dup/docs/tests/TST-0002-Y.md"
rm -f "$TMP/run-dup/docs/tests/TST-0002-Y.md.bak"
out="$(python3 "$RUNNER" --repo-root "$TMP/run-dup" 2>&1)"; code=$?
check "two notes with the same command still both report" \
  "$(printf '%s' "$out" | grep -cq 'TST-0002' && echo 0 || echo 1)" "$out"
check "the shared result names the note that ran it" \
  "$(printf '%s' "$out" | grep -q 'same command as TST-0001' && echo 0 || echo 1)" "$out"
check "the runner says how many notes shared a result" \
  "$(printf '%s' "$out" | grep -q '1 command(s) ran; 1 note(s) shared a result' && echo 0 || echo 1)" "$out"
check "sharing a result does not change the exit code" "$code" "exit $code"

# 4d. --ci runs the declared ci.suite_command once instead of every command, and
# a repo declaring none still runs them all, so nothing silently stops being run.
fixture "$TMP/ci-suite" $'status: active' 'command: "false"'
printf '\nci:\n  suite_command: "true"\n' >> "$TMP/ci-suite/SNAPSHOT.yaml"
out="$(python3 "$RUNNER" --repo-root "$TMP/ci-suite" --ci 2>&1)"; code=$?
check "--ci runs the declared suite and not the failing command" "$code" "exit $code: $out"
check "--ci names the suite it ran" \
  "$(printf '%s' "$out" | grep -q 'ci.suite' && echo 0 || echo 1)" "$out"
check "--ci says how many notes the suite covers" \
  "$(printf '%s' "$out" | grep -q 'covering 1 test note' && echo 0 || echo 1)" "$out"
out="$(python3 "$RUNNER" --repo-root "$TMP/ci-suite" 2>&1)"; code=$?
check "without --ci the note's own failing command still runs" "$([[ $code -eq 1 ]]; echo $?)" "exit $code"
fixture "$TMP/ci-none" $'status: active' 'command: "false"'
out="$(python3 "$RUNNER" --repo-root "$TMP/ci-none" --ci 2>&1)"; code=$?
check "--ci with nothing declared still runs every command" "$([[ $code -eq 1 ]]; echo $?)" "exit $code"
check "--ci with nothing declared says so" \
  "$(printf '%s' "$out" | grep -q 'no ci.suite_command' && echo 0 || echo 1)" "$out"
fixture "$TMP/ci-fail" $'status: active' 'command: "true"'
printf '\nci:\n  suite_command: "false"\n' >> "$TMP/ci-fail/SNAPSHOT.yaml"
python3 "$RUNNER" --repo-root "$TMP/ci-fail" --ci >/dev/null 2>&1; code=$?
check "--ci fails the run when the declared suite fails" "$([[ $code -eq 1 ]]; echo $?)" "exit $code"

# 4e. a failing command echoes its output, so CI says why rather than only that.
# A run reported "failing  ./gradlew test" and the log held nothing else.
fixture "$TMP/run-why" $'status: active' 'command: "echo the-reason-it-broke; exit 3"'
out="$(python3 "$RUNNER" --repo-root "$TMP/run-why" 2>&1)"
check "a failing command echoes its captured output" \
  "$(printf '%s' "$out" | grep -q 'the-reason-it-broke' && echo 0 || echo 1)" "$out"
fixture "$TMP/run-quiet" $'status: active' 'command: "echo fine"'
out="$(python3 "$RUNNER" --repo-root "$TMP/run-quiet" 2>&1)"
check "a passing command does not echo its output" \
  "$(printf '%s' "$out" | grep -q '      | ' && echo 1 || echo 0)" "$out"

# 4f. a retired test's command is not run, even under --filter (ISS-0105). Its
# subject is gone, and its command named a file deleted with it, so running it
# refused a push in project-os-deck.
fixture "$TMP/run-retired" $'status: retired' 'command: "false"'
out="$(python3 "$RUNNER" --repo-root "$TMP/run-retired" 2>&1)"; code=$?
check "a retired test's failing command does not fail the run" "$code" "exit $code: $out"
check "a retired test is not listed in the report" \
  "$(printf '%s' "$out" | grep -q 'TST-0001' && echo 1 || echo 0)" "$out"
python3 "$RUNNER" --repo-root "$TMP/run-retired" --filter TST-0001 >/dev/null 2>&1; code=$?
check "--filter naming a retired test does not run it" "$code" "exit $code"


echo "test-verdict-model: $assertions assertions, $failures failure(s)"
[[ "$failures" -eq 0 ]]
