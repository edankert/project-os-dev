---
type: "[[test]]"
id: TST-0059
aliases: ["TST-0059"]
title: "The main session is warned at its fourth code edit in a turn, and a sub-agent never is"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[TASK-0243-The-Main-Session-Is-Warned-When-It-Starts-Editing-Code-Itself]]"]
scope: feature
level: system
entrypoint: "bash ../project-os/tools/scripts/test-handover.sh"
command: "bash ../project-os/tools/scripts/test-handover.sh"
last_verified: ""
covers: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
issues: []
tasks: ["[[TASK-0243-The-Main-Session-Is-Warned-When-It-Starts-Editing-Code-Itself]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: []
---

# The main session is warned at its fourth code edit in a turn, and a sub-agent never is

## Purpose

This test proves when the warning about editing code appears, when it stays silent, and that it never refuses an edit.

## Procedure

- Run `bash ../project-os/tools/scripts/test-handover.sh` from the repo root.

## Expected results

- The script exits zero with 0 failures.
- The fourth edit call to code files in one user turn gives one warning, and so does a single edit holding more than 80 lines. The fifth call gives none.
- There is no warning for a sub-agent's edit, an exempt path, a file outside every project-os repo, or `PROJECT_OS_MAIN_EDITS=0`.
- The output never holds a `permissionDecision`.

## Adequacy (who verifies this test?)

- The assertions were added on 2026-12-29. Each new guard was removed once and a test failed. The inputs are hand-written; no live session was run.
