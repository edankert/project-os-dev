---
type: "[[requirement]]"
id: REQ-0040
aliases: ["REQ-0040"]
title: "The pre-push hook holds a push for no longer than its budget, and refuses it only when a test that needs nothing outside the commit fails"
status: implemented
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-12-19
source: ["Edwin, 2026-10-22: 'We cannot be held hostage to the testing frameworks and the tests, can you fix this?'"]
priority: high
scope: "tools/scripts/run-tests.py --pre-push and tools/scripts/hooks/pre-push"
acceptance:
  - "With prepush.suite_commands declared, the pre-push run runs those commands and no note's own command"
  - "The pre-push run ends within its budget plus the kill grace period, marks what it did not run as skipped, and does not refuse the push for it"
  - "A note whose needs: include a value in prepush.skip_needs is skipped in the pre-push run, and runs in every other run"
  - "A command that exits 75 is unrunnable, in every mode"
implements: "[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"
verifies: []
related: ["[[ADR-0025]]", "[[RISK-0009-A-Quicker-Pre-Push-Lets-More-Failures-Reach-CI]]"]
tests: ["[[TST-0052-The-Pre-Push-Run-Keeps-To-Its-Budget-And-Blocks-Only-On-A-Real-Failure]]"]
---

# A push is held only by a real failure, and only for a set time

## Statement

The pre-push hook SHALL finish within the repo's pre-push budget, 15 minutes by default, plus the kill grace period. It SHALL refuse a push only when a command it ran ended `failing`. A command it did not reach, a check that needs something outside the commit, and a command that reported a broken environment SHALL NOT refuse a push. Runs other than the pre-push run SHALL behave as before, apart from exit 75, so CI remains the verdict (ADR-0025).

## Acceptance Criteria

- [x] With `prepush.suite_commands` declared, the pre-push run runs those commands and no note's own command — evidence: `test-prepush.sh` (TST-0052), 45 assertions passing 2026-10-22
- [x] The pre-push run ends within its budget plus the grace period, marks the rest `skipped`, and exits 0 for it — evidence: `test-prepush.sh` (TST-0052), 45 assertions passing 2026-10-22
- [x] A note whose `needs:` include a skipped need is `skipped` in the pre-push run and runs in a plain run — evidence: `test-prepush.sh` (TST-0052), 45 assertions passing 2026-10-22
- [x] Exit 75 is `unrunnable` in every mode — evidence: `test-prepush.sh` (TST-0052), 45 assertions passing 2026-10-22

## Traceability

- Feature: [[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]
- Test: [[TST-0052-The-Pre-Push-Run-Keeps-To-Its-Budget-And-Blocks-Only-On-A-Real-Failure]]

## Amendment 2026-12-19

Edwin, 2026-12-19, on FEAT-0044's two conflicts with the statement above: "go with all your recommendations". Two sentences of the statement change:

- The pre-push hook SHALL refuse a push when a command it ran ended `failing`, **or when the commit fails the docs checks CI runs** (`validate-docs.sh --as-committed`). That check takes seconds and is outside the budget. Built in [[TASK-0226-The-Pre-Push-Hook-Refuses-A-Commit-That-Fails-The-Docs-Checks|TASK-0226]]; evidence: `test-prepush.sh`, 50 assertions passing 2026-12-19.
- Runs other than the pre-push run SHALL behave as before, apart from exit 75 **and apart from CI running a failing command a second time** ([[ADR-0025]], amendment of the same day). Built in [[TASK-0227-CI-Runs-A-Failing-Test-Twice-And-Names-A-Flaky-One|TASK-0227]]; evidence: `test-run-progress.sh`, 46 assertions passing 2026-12-19.
