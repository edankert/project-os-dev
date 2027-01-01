---
type: "[[requirement]]"
id: REQ-0038
aliases: ["REQ-0038"]
title: "A test run can be watched from outside the process that runs it, and nothing it starts outlives it"
status: approved
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["The owner, 2026-10-22, items 1, 2, 3 and 8 of the request that FEAT-0042 builds"]
priority: high
scope: "tools/scripts/run-tests.py and every reader of .project-os/runs/"
acceptance:
  - "run-tests.py rewrites .project-os/runs/latest.json atomically when each command starts and finishes, in the version-1 format TEST-RUNS.md defines, and keeps the previous five runs"
  - "Each command's whole output goes to its own log file, named in its entry"
  - "A line a command appends to $PROJECT_OS_TEST_PROGRESS appears in its entry while it runs"
  - "A timed-out command's whole process group is stopped, TERM then KILL, so no process it started outlives the runner"
  - "The runner's own lines reach a file or pipe as they are printed"
implements: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
verifies: []
related: ["[[ADR-0025]]"]
tests: ["[[TST-0048-The-Runner-Writes-A-Progress-File-And-Leaves-No-Process-Behind]]", "[[TST-0049-The-Terminal-View-And-The-Segment-Read-The-Progress-File]]"]
---

# A test run can be watched from outside the runner, and nothing it starts outlives it

## Statement

While `run-tests.py` runs, its progress SHALL be readable from another process through `.project-os/runs/latest.json`, a versioned format defined once in `tools/instructions/TEST-RUNS.md`. The runner SHALL write that file atomically and SHALL never write to a note (ADR-0025). A command that runs out of time SHALL take every process it started with it.

## Acceptance Criteria

- [ ] The progress file is rewritten atomically at each command's start and finish, in format version 1, and the previous five runs are kept — evidence:
- [ ] Each command's whole output is in its own log, named in its entry — evidence:
- [ ] A progress line from `$PROJECT_OS_TEST_PROGRESS` appears in the command's entry while it runs — evidence:
- [ ] A timed-out command's process group is stopped, TERM then KILL, leaving nothing behind — evidence:
- [ ] The runner's lines reach a file as printed — evidence:

## Traceability

- Implements: [[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]
- Verified by: `../project-os/tools/scripts/test-run-progress.sh` ([[TST-0048-The-Runner-Writes-A-Progress-File-And-Leaves-No-Process-Behind|TST-0048]]), `../project-os/tools/scripts/test-test-status.sh` ([[TST-0049-The-Terminal-View-And-The-Segment-Read-The-Progress-File|TST-0049]])
