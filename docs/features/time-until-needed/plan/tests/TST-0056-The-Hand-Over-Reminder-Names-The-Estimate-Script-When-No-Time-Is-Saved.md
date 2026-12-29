---
type: "[[test]]"
id: TST-0056
aliases: ["TST-0056"]
title: "The hand-over reminder names the estimate script when no time is saved"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]"]
scope: feature
level: system
entrypoint: "bash ../project-os/tools/scripts/test-handover.sh"
command: "bash ../project-os/tools/scripts/test-handover.sh"
last_verified: ""
covers: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
issues: []
tasks: ["[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
related: []
---

# The hand-over reminder names the estimate script when no time is saved

## Purpose

This test proves that the reminder a long turn gets also asks for an estimate when the session has none open, and does not ask when one is open or in a second git worktree.

## Procedure

- Run `bash ../project-os/tools/scripts/test-handover.sh` from the repo root.

## Expected results

- The script exits zero with 0 failures. On 2026-12-29 it ran 105 assertions, the older hand-over checks included.

## Adequacy (who verifies this test?)

- The estimate files in the test are written by `estimate.py` itself, so the reminder and the script cannot drift apart on the format.
