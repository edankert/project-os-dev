---
type: "[[task]]"
id: TASK-0227
aliases: ["TASK-0227"]
title: "In CI, a failing test command runs a second time, and one that then passes is named as flaky"
status: doing
phase: ""
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
parent: "[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"
effort: "M"
due: ""
depends: []
blocks: []
related: ["[[ADR-0025]]", "[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]", "[[RISK-0010-A-Second-Run-Can-Hide-A-Real-Intermittent-Defect]]"]
tests: ["[[TST-0053-A-Push-Gets-A-Docs-Verdict-And-A-Tests-Verdict-And-A-Flaky-Test-Is-Named]]"]
---

# In CI, a failing test command runs a second time, and one that then passes is named as flaky

About 10 of the test failures in CI since July passed on the next run with no change to the code under test. Each one turned a whole push red and sent someone to investigate. A second run in CI separates those from real failures, and naming each one keeps the flaky test visible so it still gets fixed.

**Waits for the owner's decision:** REQ-0040 says runs other than the pre-push run behave as before, and ADR-0025 says the CI run is the verdict (FEAT-0044, open questions 2 and 3).

## Definition of Done
- [x] With `CI` set, `run-tests.py` runs a command that ended `failing` once more. If the second run passes, the command counts as `passing`, and the run is marked flaky. If it fails again, it counts as `failing`.
- [x] At the end of the run, `run-tests.py` prints one line per flaky command, naming the test note's ID (or the suite command) and the first run's failure summary.
- [x] For each flaky command it prints a GitHub annotation, `::warning title=Flaky test::<name> failed once and passed on the second run`, so the run's summary page shows it.
- [x] `PROJECT_OS_CI_RETRIES=0` turns the retry off. Any other value is the number of extra runs; the default is 1.
- [x] Without `CI`, and in a `--pre-push` run, a failing command runs once, as today.
- [x] Only `failing` is retried. `unrunnable` and `timed_out` are not.
- [x] The progress file records that a command was flaky, and TEST-RUNS.md says how, so `ci-status.py` and the cockpit's Tests page can show it later.
- [x] A test script (`test-run-progress.sh` extended, or a new one) checks: a command that fails on its first run and passes on its second counts as passing in CI, is named, and prints the annotation; the same command fails without `CI` and with `PROJECT_OS_CI_RETRIES=0`; a command that always fails is `failing`. Each assertion fails with the retry removed.
- [x] REQ-0040 and ADR-0025 are amended, or a new note written, as the owner decides.

## Steps
- [x] Retry in `run-tests.py`, and the end-of-run lines and annotation
- [x] Progress file field and TEST-RUNS.md
- [x] Tests
- [x] REQ-0040 and ADR-0025 as decided

## Notes

- In a repo with `ci.suite_command`, the whole suite is retried, which can double that step's time on a red run (your-health's Gradle suite). RISK-0010 records this.
- A test that needs a "fail once, then pass" command can use a marker file in a temporary folder: the command fails when the file is missing and creates it.

## Result

2026-12-19: in CI a command that ends `failing` runs once more; a pass then counts as passing, prints `flaky` on its line, is named at the end of the run and in a `::warning`, and carries `flaky: true` in the run file. A command that could not run or timed out is not run again. `PROJECT_OS_CI_RETRIES=0` turns it off. `test-run-progress.sh`: 46 assertions, 0 failures. ADR-0025 and REQ-0040 are amended.
