---
type: "[[task]]"
id: TASK-0226
aliases: ["TASK-0226"]
title: "The pre-push hook refuses a commit that fails the docs checks the working tree passes"
status: doing
phase: ""
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
parent: "[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"
effort: "S"
due: ""
depends: []
blocks: []
related: ["[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]"]
tests: ["[[TST-0053-A-Push-Gets-A-Docs-Verdict-And-A-Tests-Verdict-And-A-Flaky-Test-Is-Named]]"]
---

# The pre-push hook refuses a commit that fails the docs checks the working tree passes

All four documentation failures in CI since July were a commit that differed from the working tree: a status or a derived field updated in the file but not staged. `validate-docs.sh --as-committed` finds that in seconds, but only LIFECYCLE.md close-out step 8 asks anyone to run it.

**Waits for the owner's decision:** REQ-0040 says the hook refuses a push only for a failing test command. This task adds a second reason (FEAT-0044, open question 1).

## Definition of Done
- [x] `tools/scripts/hooks/pre-push` runs `bash tools/scripts/validate-docs.sh --as-committed` before `run-tests.py --pre-push`.
- [x] When it fails, the hook prints the validator's findings and a line saying the commit fails checks the working tree may pass, and how to fix it (stage the file and amend, or commit the change). It exits 1 and runs no tests.
- [x] When it passes, the hook goes on to the tests as before.
- [x] A repo without `validate-docs.sh` skips the check, the same way the hook skips the tests without `run-tests.py`.
- [x] `test-prepush.sh` gains assertions: a commit whose `SNAPSHOT.yaml` has an unstaged fix is refused and no test runs; a clean commit reaches the tests. Each assertion fails with the hook change reverted.
- [x] `tools/instructions/HOOKS.md` describes the new step. LIFECYCLE.md close-out step 8 says the hook now runs it.
- [x] REQ-0040 is amended or left as the owner decides.

## Steps
- [x] Hook
- [x] Tests in `test-prepush.sh`
- [x] HOOKS.md and LIFECYCLE.md

## Notes

- Assumption: `PROJECT_OS_SKIP_PREPUSH=1` skips only the tests, as its message says today; `--no-verify` skips both. Recorded in FEAT-0044, "Assumptions".
- The check covers the commit at `HEAD`. A push of a different ref is not covered; that is rare, and CI still checks it.

## Result

2026-12-19: the hook runs `validate-docs.sh --as-committed` before the tests and refuses the push when it fails. `PROJECT_OS_SKIP_PREPUSH=1` skips the tests and not this check; `--no-verify` skips both. `test-prepush.sh`: 50 assertions, 0 failed. HOOKS.md and LIFECYCLE.md step 8 say so. REQ-0040 is amended.
