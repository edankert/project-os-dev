---
type: "[[test]]"
id: TST-0049
aliases: ["TST-0049"]
title: "test-status.py draws a run once, marks a run whose runner is gone as stopped, and prints the status-line segment for a running run, a failed one and a red CI run, and nothing otherwise"
status: active
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
scope: feature
level: integration
entrypoint: "../project-os/tools/scripts/test-test-status.sh"
command: "bash ../project-os/tools/scripts/test-test-status.sh"
covers: ["[[REQ-0038-A-Test-Run-Can-Be-Watched-From-Outside-The-Runner]]"]
issues: []
tasks: ["[[TASK-0213-A-Terminal-View-And-A-Status-Line-Segment-Read-The-Progress-File]]"]
artifacts: []
adequacy: "Written beside the code; each assertion compares the exact text a reader sees. 22 passing 2026-10-22."
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
---

# Test-status.py draws a run once, marks a run whose runner is gone as stopped, and prints the status-line segment for a running run, a failed one and a red CI run, and nothing otherwise

## Purpose

Hand-written progress and CI files in a fixture repo. The harness runs `test-status.py --once` and `--segment` and checks the header, the blocks, the lines under them, and the segment's text in each case.

> **Status is evidence, not intent.** Who writes a test's status, and what a `command:` changes, is stated once in `tools/instructions/STATUSES.md` `[[test]]`; `python3 tools/scripts/run-tests.py --filter TST-0049` reproduces the run locally without writing anything.

## Adequacy (who verifies this test?)

Each assertion compares the exact line a reader sees, so a change to the view or the segment fails it. It caught one real case while it was written: a finished run's first failure is shown as `TST-0002 +1` when its command is shared. 22 assertions passing on 2026-10-22, run three times in a row.
