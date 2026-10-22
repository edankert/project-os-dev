---
type: "[[test]]"
id: TST-0048
aliases: ["TST-0048"]
title: "run-tests.py writes the progress file and one log per command, copies progress lines, stops a timed-out command's whole process group, and prints its lines as they happen"
status: active
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
scope: feature
level: integration
entrypoint: "../project-os/tools/scripts/test-run-progress.sh"
command: "bash ../project-os/tools/scripts/test-run-progress.sh"
covers: ["[[REQ-0038-A-Test-Run-Can-Be-Watched-From-Outside-The-Runner]]"]
issues: []
tasks: ["[[TASK-0211-The-Runner-Writes-A-Progress-File-And-One-Log-Per-Command]]", "[[TASK-0212-A-Timed-Out-Command-Leaves-No-Process-And-The-Runners-Lines-Arrive-As-Printed]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
---

# Run-tests.py writes the progress file and one log per command, copies progress lines, stops a timed-out command's whole process group, and prints its lines as they happen

## Purpose

A fixture repo with test notes whose commands pass, fail, time out, report progress, and start a child that outlives the shell. The harness runs `run-tests.py` against it and checks the progress file's format and states, the logs, the progress line in a running command's entry, that no process is left after a timeout, and that the runner's first line is in its output file before the run ends.

> **Status is evidence, not intent.** Who writes a test's status, and what a `command:` changes, is stated once in `tools/instructions/STATUSES.md` `[[test]]`; `python3 tools/scripts/run-tests.py --filter TST-0048` reproduces the run locally without writing anything.

## Adequacy (who verifies this test?)

Filled in when the harness exists: which assertion fails when each fix is undone.
