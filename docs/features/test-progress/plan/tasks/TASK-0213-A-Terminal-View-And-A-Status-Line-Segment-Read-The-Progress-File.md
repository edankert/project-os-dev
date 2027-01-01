---
type: "[[task]]"
id: TASK-0213
aliases: ["TASK-0213"]
title: "test-status.py draws the run in a terminal, once or live, and prints a one-line segment for a status line"
status: done
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
parent: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
effort: "M"
due: ""
depends: ["[[TASK-0211-The-Runner-Writes-A-Progress-File-And-One-Log-Per-Command]]"]
blocks: []
related: ["[[REQ-0038-A-Test-Run-Can-Be-Watched-From-Outside-The-Runner]]"]
tests: ["[[TST-0049-The-Terminal-View-And-The-Segment-Read-The-Progress-File]]"]
---

# Test-status.py draws the run in a terminal, once or live, and prints a one-line segment for a status line

A person can run `test-status.py` in a second terminal while a push runs and see one block per command, with the failing, timed-out and running ones listed underneath. An agent runs `--once`.

## Definition of Done
- [x] `test-status.py` draws a header (repo, source, elapsed time, finished of total), one block per command, and a line each for failing, timed-out, unrunnable and running commands.
- [x] `--watch` redraws every second until the run ends; `--once` prints once. With neither, it watches on a terminal and prints once otherwise.
- [x] A run whose runner is gone (same host, pid not alive) is shown as stopped, not running.
- [x] `--segment` prints `tests 44/139 ✗1 ⏱2 ▶ TST-0270 8m` during a run, the failures of a finished failing run, and `CI ✗ <workflow> <commit>` from `.project-os/ci/latest.json`; nothing when there is nothing to show. It accepts Claude Code's status-line JSON on stdin to find the repo.
- [x] It reads only the two files and never calls the network.
- [x] `test-test-status.sh` covers each of these.

## Steps
- [x] View and flags
- [x] Segment
- [x] Test script

## Notes

Built in project-os c5f0da7.

- `test-test-status.sh` (TST-0049), 22 assertions passing: the header, the blocks in order, the failing, timed-out and running lines with reason and progress, the logs folder, the segment while running, with a red CI workflow, red with a newer run in progress, running after a green one, a stopped runner, a finished failing run, a passing run (prints nothing), the status-line JSON on stdin, a folder inside the repo with nothing on stdin, an unknown format version, and no run file.
- The grid uses ⧗ for a timed-out command because ⏱ is drawn two columns wide in many terminals; the lines under it and the segment use ⏱, as the owner's sketch does.
- The rule for when a CI workflow is red is stated once, in `ci-status.py`; `test-status.py` loads it with `importlib`, as `release-test-tags.py` loads `release-test.py`.
