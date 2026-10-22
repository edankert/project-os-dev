---
type: "[[task]]"
id: TASK-0219
aliases: ["TASK-0219"]
title: "A command that exits 75 counts as unrunnable, and env-guard.py turns a known simulator or emulator failure into 75"
status: doing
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
- [ ] `run-tests.py` treats exit 75 as `unrunnable` with the reason "the environment was not usable (exit 75)", in every mode.
- [ ] `env-guard.py [--preset xcodebuild|android-device]... [--match REGEX]... -- CMD...` runs CMD, passes its output through as it arrives, and exits 75 when CMD fails and its output matched a pattern. Otherwise it exits with CMD's code. It forwards INT and TERM to CMD.
- [ ] The `xcodebuild` preset matches a test runner that crashed or exited before connecting, a simulator that would not boot, and `simctl` timing out. The `android-device` preset matches no device, an offline device, and an emulator that did not boot.
- [ ] TESTING.md and the test-authoring skill say when to wrap a command, and that a pattern names a tool failure that happens before any test runs, never a test's own failure.

## Steps
- [ ] Runner
- [ ] `env-guard.py`
- [ ] Docs
- [ ] Tests in `test-prepush.sh`
