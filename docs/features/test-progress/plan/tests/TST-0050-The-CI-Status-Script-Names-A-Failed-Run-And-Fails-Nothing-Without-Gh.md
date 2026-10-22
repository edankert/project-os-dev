---
type: "[[test]]"
id: TST-0050
aliases: ["TST-0050"]
title: "ci-status.py saves each workflow's latest run, names the failing tests from the uploaded progress file, prints the session line, reuses a fresh result, waits for a run to end, and exits 0 without gh"
status: active
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
scope: feature
level: integration
entrypoint: "../project-os/tools/scripts/test-ci-status.sh"
command: "bash ../project-os/tools/scripts/test-ci-status.sh"
covers: ["[[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]"]
issues: []
tasks: ["[[TASK-0214-CI-Results-Are-Fetched-And-Named-At-Session-Start-And-After-A-Push]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
---

# Ci-status.py saves each workflow's latest run, names the failing tests from the uploaded progress file, prints the session line, reuses a fresh result, waits for a run to end, and exits 0 without gh

## Purpose

A fake `gh` on PATH answers `run list`, `run view` and `run download` from fixture files. The harness checks the saved file, the failing test IDs, the session line, that a fresh result makes no `gh` call, `--wait` on a run that finishes, and a PATH with no `gh`.

> **Status is evidence, not intent.** Who writes a test's status, and what a `command:` changes, is stated once in `tools/instructions/STATUSES.md` `[[test]]`; `python3 tools/scripts/run-tests.py --filter TST-0050` reproduces the run locally without writing anything.

## Adequacy (who verifies this test?)

Filled in when the harness exists: which assertion fails when each fix is undone.
