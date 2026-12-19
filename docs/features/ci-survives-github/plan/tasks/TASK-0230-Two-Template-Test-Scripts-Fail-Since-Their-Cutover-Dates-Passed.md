---
type: "[[task]]"
id: TASK-0230
aliases: ["TASK-0230"]
title: "Two template test scripts fail since their rules' cutover dates passed"
status: done
phase: ""
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
parent: "[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"
effort: "XS"
due: ""
depends: []
blocks: []
related: []
tests: []
---

# Two template test scripts fail since their rules' cutover dates passed

`test-verdict-model.sh` and `test-ledger-checks.sh` fail in the template today, 2026-12-19, with no change to the code they test. Each asserts that a rule is still a warning, and the rule became an error on a calendar date. Found while running every template test for TASK-0225, TASK-0228 and TASK-0229; fixed in the same session under QUALITY.md's rule for a defect found elsewhere whose cause is known.

## What fails

- `test-verdict-model.sh`, 3 of 35: "COMMAND-VERDICT is a warning before the cutover" and "the stamped fixture still exits 0" (COMMAND-VERDICT became an error on 2026-12-02), and "a manual test at passing with a fresh last_verified passes the gate" (TEST-ENTRYPOINT became an error on 2026-11-12, and the fixture does not say `kind: manual`).
- `test-ledger-checks.sh`, 1 assertion: "LEDGER-FIELD warns before its 2026-12-17 promotion".

The template's CI has not run since 2026-10-22 (17 commits are not pushed), so nothing reported it.

## Definition of Done
- [x] `test-ledger-checks.sh` sets the validator's date itself: the day before the cutover for "warns", the cutover day for "errors". It no longer reads today's date.
- [x] `test-verdict-model.sh` asserts what COMMAND-VERDICT does now that its date has passed: an error, and a non-zero exit. Its manual fixture says `kind: manual`.
- [x] Both scripts exit 0, and every other `tools/scripts/test-*.sh` still does.

## Notes

- The same cause, a rule that changes on a date, makes `validate-docs.sh` fail in 11 of the 27 repos today. That is a decision about ADR-0011 and is not part of this task.

## Result

2026-12-19, in the template's working tree (not committed): `test-ledger-checks.sh` 50 unit assertions and `test-verdict-model.sh` 35 assertions, 0 failures each. All 40 `tools/scripts/test-*.sh` and the three `test-*.py` scripts exit 0.
