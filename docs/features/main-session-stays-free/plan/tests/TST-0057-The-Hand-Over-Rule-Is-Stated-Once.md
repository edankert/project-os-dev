---
type: "[[test]]"
id: TST-0057
aliases: ["TST-0057"]
title: "The hand-over rule is stated once, and no text gives another limit"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[TASK-0241-One-Rule-Says-The-Main-Session-Hands-Over-Long-Work-And-Stays-Free]]"]
scope: feature
level: system
entrypoint: "bash ../project-os/tools/scripts/test-pause-rule.sh"
command: "bash ../project-os/tools/scripts/test-pause-rule.sh"
last_verified: ""
covers: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
issues: []
tasks: ["[[TASK-0241-One-Rule-Says-The-Main-Session-Hands-Over-Long-Work-And-Stays-Free]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: []
---

# The hand-over rule is stated once, and no text gives another limit

## Purpose

This test proves that `LIFECYCLE.md` holds the hand-over rule and the one-writer rule, and that no other text still gives the old limit.

## Procedure

- Run `bash ../project-os/tools/scripts/test-pause-rule.sh` from the repo root.

## Expected results

- The script exits zero with 0 failures.
- It fails when the rule, the words "not a pause" or the one-writer sentence is missing from `LIFECYCLE.md`.
- It fails when a file under `tools/`, `.claude/`, `.codex/` or `.cursor/` says "ten tool calls".

## Adequacy (who verifies this test?)

- The assertions were added on 2026-12-29. Removing each checked sentence, and putting the old limit back, each made the script fail.
- The word limit is TST-0006. The hint's wording is in `test-hooks.sh` (TST-0007) and the reminder's in `test-handover.sh` (TST-0056).
