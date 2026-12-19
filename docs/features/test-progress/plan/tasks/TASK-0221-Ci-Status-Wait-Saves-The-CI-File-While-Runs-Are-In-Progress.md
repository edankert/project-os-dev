---
type: "[[task]]"
id: TASK-0221
aliases: ["TASK-0221"]
title: "ci-status.py --wait saves the CI file while runs are in progress, so a reader shows CI running during the wait"
status: done
phase: ""
owner: user:edwin
created: 2026-10-24
updated: 2026-10-24
source: ["[[project-os-cockpit#FEAT-0162-The-Strip-Above-The-Terminal-Says-Where-The-Project-Stands]], Findings"]
parent: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
effort: "XS"
due: ""
depends: []
blocks: []
related: ["[[TASK-0220-A-Terminal-Can-Turn-Off-The-Project-Line]]"]
tests: []
---

# ci-status.py --wait saves the CI file while runs are in progress

`ci-status.py --wait` polled `gh` and saved `.project-os/ci/latest.json` only after every run on the pushed commit had finished. The cockpit's strip above its terminal reads that file, and Edwin wants it to show "waiting for CI/CD to return". With the project line off in cockpit terminals (TASK-0220), nothing else refreshes the file during a run.

## Definition of Done

- [x] Each change in the runs' states during the wait, while any run is still running, saves the file: one extra fetch per change, not per poll.
- [x] `test-ci-status.sh` checks that a run still in progress when `--wait` gives up is saved as in progress. It fails without the change.
- [x] `tools/instructions/TEST-RUNS.md` says when `--wait` writes the file.

## Verification

- project-os `411768c`. `test-ci-status.sh`: 29 assertions, 0 failures; 1 failure with `ci-status.py` reverted.
