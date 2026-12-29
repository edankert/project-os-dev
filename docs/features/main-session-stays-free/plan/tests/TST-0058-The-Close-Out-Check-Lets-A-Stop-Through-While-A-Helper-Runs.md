---
type: "[[test]]"
id: TST-0058
aliases: ["TST-0058"]
title: "The close-out check lets a stop through while a helper runs, and checks at the next one"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[TASK-0242-The-Close-Out-Check-Waits-While-A-Helper-Still-Runs]]"]
scope: feature
level: system
entrypoint: "bash ../project-os/tools/scripts/test-hooks.sh"
command: "bash ../project-os/tools/scripts/test-hooks.sh"
last_verified: ""
covers: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
issues: []
tasks: ["[[TASK-0242-The-Close-Out-Check-Waits-While-A-Helper-Still-Runs]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: []
---

# The close-out check lets a stop through while a helper runs, and checks at the next one

## Purpose

This test proves that the Stop hook waits while a helper (a sub-agent, or a workflow of sub-agents) runs and does its whole check at the first stop after that.

## Procedure

- Run `bash ../project-os/tools/scripts/test-hooks.sh` from the repo root.

## Expected results

- The script exits zero with 0 failures.
- With a running helper the hook prints nothing, also when the notes are broken, and the write marker is still there.
- With a running shell command, monitor or task of an unknown kind, the hook checks as usual.
- At the next stop with no running helper, broken notes block it. With sound notes, an unfinished focus task blocks it once.
- With only ended helpers, an empty list, no list, a list that is not a list, or a `jq` that fails, the hook checks as before.

## Adequacy (who verifies this test?)

- The assertions were added on 2026-12-29. Each new guard was removed once and a test failed. The inputs are hand-written; no live Stop input was recorded.
