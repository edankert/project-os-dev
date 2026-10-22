---
type: "[[task]]"
id: TASK-0211
aliases: ["TASK-0211"]
title: "run-tests.py writes .project-os/runs/latest.json as it goes, one log per command, and copies a command's progress lines into its entry"
status: done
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
- [x] `tools/instructions/TEST-RUNS.md` defines the run file, format version 1: the run's start, source (pre-push, local or ci), repo, commit and state, and per command its test IDs, state, start, duration, short reason, log path and newest progress line.
- [x] `run-tests.py` rewrites `.project-os/runs/latest.json` and `.project-os/runs/<run>/run.json` when each command starts and finishes, through a temp file and a rename, and keeps the five newest run folders.
- [x] Each command's whole output goes to `.project-os/runs/<run>/logs/NNN.log`; a failing command's last 40 lines are still echoed as before.
- [x] The runner sets `PROJECT_OS_TEST_PROGRESS` per command and copies the newest valid line into the entry about once a second while the command runs.
- [x] `.project-os/.gitignore` holds `*`, written by the runner when it creates the folder.
- [x] `--source` names the source; without it the source is `ci` when `CI` is set, else `local`. The `--ci` suite path writes the same file, with one command covering every note.
- [x] The test-authoring skill states the progress-line format, with a Gradle example and a note on xcodebuild.
- [x] `test-run-progress.sh` covers each of these.

## Steps
- [x] TEST-RUNS.md
- [x] Runner: progress file, logs, progress lines
- [x] Skill text and the Gradle example
- [x] Test script

## Notes

Built in project-os 7aafe6c, synced here 2026-10-22.

- `tools/instructions/TEST-RUNS.md` defines both formats, version 1; it is listed in `tools/instructions/README.md`, `docs/INDEX.md` and `CLAUDE.md`, which the validator's INDEX-COVERAGE check requires.
- `test-run-progress.sh` (TST-0048), 32 assertions passing: format and version, states, a shared command as one entry, the whole log, `run.json` equal to `latest.json`, no temporary file left, `.project-os/` not in `git status`, the source under `CI`, the `--ci` suite as one entry, a progress line visible while the command runs, 60 reads during a run that all parsed, and five run folders kept after seven runs.
- The Gradle init script was run on a three-test JUnit project with Gradle 8.13, offline, through `run-tests.py`: the entry ended `failing` with progress `{'done': 3, 'failed': 1, 'now': 'AddRiderFlowTest'}`. The xcodebuild filter was run on sample lines only; the skill says it is a sketch.
- `printed()` keeps a timed-out command printed and counted as unrunnable, so `test-verdict-model.sh` (35 assertions) passes unchanged. That test greps the runner for the name of pathlib's text-writing method as a stand-in for "never writes to a note", so the runner writes with `open()`.
- The validator's citation check skips `.project-os/` paths, which exist only at run time.
