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
adequacy: "With os.killpg replaced by killing only the shell, 2 assertions fail (the child is left running); with line buffering removed, 1 fails; against the runner at project-os 195f398, 27 of 32 fail. 32 passing 2026-10-22."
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

Each fix was undone in a copy of the runner and the harness run against it with `RUNNER=`:

- `os.killpg` replaced by killing only the shell: "the child the command started is gone" and "and leaves no child behind" fail.
- `sys.stdout.reconfigure(line_buffering=True)` removed: "the first test's line is in the file while the second runs" fails.
- The runner as it was at project-os 195f398: 27 of 32 fail, those three among them.

32 assertions passing on 2026-10-22, on macOS, with `GITHUB_SHA` set as on a CI runner.
