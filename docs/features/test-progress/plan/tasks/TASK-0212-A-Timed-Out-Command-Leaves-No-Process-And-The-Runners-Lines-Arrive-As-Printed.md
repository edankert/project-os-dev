---
type: "[[task]]"
id: TASK-0212
aliases: ["TASK-0212"]
title: "A timed-out test command's whole process group is stopped, and the runner's own lines arrive as they are printed"
status: done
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
- [x] Each command starts with `start_new_session=True`. On a timeout the runner sends TERM to the whole group, waits a grace period, then sends KILL.
- [x] INT, TERM and HUP sent to the runner stop the running command's group, mark the run `interrupted` and exit 130 (RISK-0008).
- [x] The runner's stdout is line-buffered, so each line reaches a file as it is printed.
- [x] A test starts a command that starts a child and sleeps past the timeout, and finds no process left; it fails on the old `run_one()`.
- [x] A test runs the runner with stdout to a file and reads its first line while a later command is still running; it fails without line buffering.

## Steps
- [x] Process groups and signal handling
- [x] Line-buffered output
- [x] Two tests, each checked against the old code

## Notes

Built in project-os 7aafe6c, with TASK-0211, because both change `run_one()`.

- Process groups: `start_new_session=True`, and `stop_group()` sends TERM to the group, waits `PROJECT_OS_TEST_KILL_GRACE` seconds (10 by default), then KILL.
- INT, TERM and HUP raise `Interrupted`, which stops the running command's group, marks the run and the command `interrupted`, and exits 128 plus the signal number (RISK-0008).
- `sys.stdout.reconfigure(line_buffering=True)` at the start of `main()`.
- Evidence that each test would have failed before the fix, from `test-run-progress.sh` with `RUNNER=` pointing at a changed copy: with `os.killpg` replaced by killing only the shell, "the child the command started is gone" and "and leaves no child behind" fail. With line buffering removed, "the first test's line is in the file while the second runs" fails. Against the runner as it was at project-os 195f398, those three fail too (27 of 32 in all, since it writes no progress file).
- Those runs left `sleep 300` processes behind, which is the bug itself. They were stopped by pid, and the test now stops what a broken runner leaves, by the pids the fixture writes.
