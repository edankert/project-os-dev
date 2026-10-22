---
type: "[[task]]"
id: TASK-0219
aliases: ["TASK-0219"]
title: "A command that exits 75 counts as unrunnable, and env-guard.py turns a known simulator or emulator failure into 75"
status: done
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"]
parent: "[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"
effort: "S"
due: ""
depends: []
blocks: []
related: ["[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]", "[[RISK-0009-A-Quicker-Pre-Push-Lets-More-Failures-Reach-CI]]"]
tests: ["[[TST-0052-The-Pre-Push-Run-Keeps-To-Its-Budget-And-Blocks-Only-On-A-Real-Failure]]"]
---

# A command that exits 75 is unrunnable, and env-guard.py turns a known tool failure into 75

your-trainer's TST-0022 failed because the simulator killed the app "before establishing connection". The code was fine, and the push was refused.

## Definition of Done
- [x] `run-tests.py` treats exit 75 as `unrunnable` with the reason "the environment was not usable (exit 75)", in every mode.
- [x] `env-guard.py [--preset xcodebuild|android-device]... [--match REGEX]... -- CMD...` runs CMD, passes its output through as it arrives, and exits 75 when CMD fails and its output matched a pattern. Otherwise it exits with CMD's code. It forwards INT and TERM to CMD.
- [x] The `xcodebuild` preset matches a test runner that crashed or exited before connecting, a simulator that would not boot, and `simctl` timing out. The `android-device` preset matches no device, an offline device, and an emulator that did not boot.
- [x] TESTING.md and the test-authoring skill say when to wrap a command, and that a pattern names a tool failure that happens before any test runs, never a test's own failure.

## Steps
- [x] Runner
- [x] `env-guard.py`
- [x] Docs
- [x] Tests in `test-prepush.sh`

## Notes

Built in project-os ad7b307.

- Exit 75 returns `unrunnable` with the command's last line in the reason. In CI, as for any unrunnable test, the run fails unless `PROJECT_OS_ALLOW_UNRUNNABLE=1`.
- `env-guard.py` reads the output line by line as it passes it through, and turns a failure into 75 only after a pattern matched. With no pattern it refuses to run, because it would change nothing.
- Found while testing: `fm_get()` stripped every quote at either end, so `command: "sh -c 'exit 70'"` lost its closing `'`. It now unquotes as YAML does, ignoring a trailing ` # comment`. Over the fleet's 465 commands, 5 read differently, each more correctly: four your-sudoku commands with `\"` escapes, and a project-os-cockpit note whose empty command was followed by a comment and used to run that comment.
- Evidence: `test-prepush.sh`, the exit-75 and env-guard assertions.
