---
type: "[[task]]"
id: TASK-0212
aliases: ["TASK-0212"]
title: "A timed-out test command's whole process group is stopped, and the runner's own lines arrive as they are printed"
status: backlog
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
parent: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
effort: "S"
due: ""
depends: ["[[TASK-0211-The-Runner-Writes-A-Progress-File-And-One-Log-Per-Command]]"]
blocks: []
related: ["[[REQ-0038-A-Test-Run-Can-Be-Watched-From-Outside-The-Runner]]", "[[RISK-0008-Killing-A-Timed-Out-Commands-Process-Group-Can-Reach-Further-Than-The-Test]]"]
tests: ["[[TST-0048-The-Runner-Writes-A-Progress-File-And-Leaves-No-Process-Behind]]"]
---

# A timed-out test command's whole process group is stopped, and the runner's own lines arrive as they are printed

Two runner faults from your-trainer, 2026-10-21: on a timeout only the shell from `shell=True` was killed, and two Gradle processes ran on for 18 hours; and the runner's stdout reached the hook's log in 8 KB steps.

## Definition of Done
- [ ] Each command starts with `start_new_session=True`. On a timeout the runner sends TERM to the whole group, waits a grace period, then sends KILL.
- [ ] INT, TERM and HUP sent to the runner stop the running command's group, mark the run `interrupted` and exit 130 (RISK-0008).
- [ ] The runner's stdout is line-buffered, so each line reaches a file as it is printed.
- [ ] A test starts a command that starts a child and sleeps past the timeout, and finds no process left; it fails on the old `run_one()`.
- [ ] A test runs the runner with stdout to a file and reads its first line while a later command is still running; it fails without line buffering.

## Steps
- [ ] Process groups and signal handling
- [ ] Line-buffered output
- [ ] Two tests, each checked against the old code

## Notes

Filled in as the work lands.
