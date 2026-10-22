---
type: "[[task]]"
id: TASK-0211
aliases: ["TASK-0211"]
title: "run-tests.py writes .project-os/runs/latest.json as it goes, one log per command, and copies a command's progress lines into its entry"
status: backlog
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
parent: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
effort: "M"
due: ""
depends: []
blocks: []
related: ["[[REQ-0038-A-Test-Run-Can-Be-Watched-From-Outside-The-Runner]]"]
tests: ["[[TST-0048-The-Runner-Writes-A-Progress-File-And-Leaves-No-Process-Behind]]"]
---

# Run-tests.py writes .project-os/runs/latest.json as it goes, one log per command, and copies a command's progress lines into its entry

While `run-tests.py` runs, another process can read how far it has got. Today its only output is its own stdout, which arrives late when it goes to a file, and a command's output is kept only when the command fails.

## Definition of Done
- [ ] `tools/instructions/TEST-RUNS.md` defines the run file, format version 1: the run's start, source (pre-push, local or ci), repo, commit and state, and per command its test IDs, state, start, duration, short reason, log path and newest progress line.
- [ ] `run-tests.py` rewrites `.project-os/runs/latest.json` and `.project-os/runs/<run>/run.json` when each command starts and finishes, through a temp file and a rename, and keeps the five newest run folders.
- [ ] Each command's whole output goes to `.project-os/runs/<run>/logs/NNN.log`; a failing command's last 40 lines are still echoed as before.
- [ ] The runner sets `PROJECT_OS_TEST_PROGRESS` per command and copies the newest valid line into the entry about once a second while the command runs.
- [ ] `.project-os/.gitignore` holds `*`, written by the runner when it creates the folder.
- [ ] `--source` names the source; without it the source is `ci` when `CI` is set, else `local`. The `--ci` suite path writes the same file, with one command covering every note.
- [ ] The test-authoring skill states the progress-line format, with a Gradle example and a note on xcodebuild.
- [ ] `test-run-progress.sh` covers each of these.

## Steps
- [ ] TEST-RUNS.md
- [ ] Runner: progress file, logs, progress lines
- [ ] Skill text and the Gradle example
- [ ] Test script

## Notes

Filled in as the work lands.
