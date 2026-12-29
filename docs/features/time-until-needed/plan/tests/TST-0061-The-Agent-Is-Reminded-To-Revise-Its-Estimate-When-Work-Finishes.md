---
type: "[[test]]"
id: TST-0061
aliases: ["TST-0061"]
title: "The agent is reminded to revise its estimate when work finishes"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[TASK-0245-The-Agent-Is-Reminded-To-Revise-Its-Estimate-When-A-Task-Finishes]]"]
scope: feature
level: system
entrypoint: "bash ../project-os/tools/scripts/test-handover.sh"
command: "bash ../project-os/tools/scripts/test-handover.sh"
last_verified: ""
covers: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
issues: []
tasks: ["[[TASK-0245-The-Agent-Is-Reminded-To-Revise-Its-Estimate-When-A-Task-Finishes]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
related: []
---

# The agent is reminded to revise its estimate when work finishes

## Purpose

This test proves that the main session is reminded to revise an open estimate when a helper finishes or when it sets a task to done, and that it hears nothing in every other case.

## Procedure

- Run `bash ../project-os/tools/scripts/test-handover.sh` from the repo root.

## Expected results

- The script exits zero with 0 failures. It ran 201 assertions on 2026-12-29, 48 of them for this reminder.

## Adequacy (who verifies this test?)

- The implementer removes each guard once and a test must fail. Done on 2026-12-29 for: the sub-agent check, the off switch, the tag at the start of the prompt, the helper kinds, the tool name, the task-note file name, the patch's added and removed lines, the old and new text when there is no patch, the finished estimate, the two minutes after a save, the two minutes after a reminder, the passed latest time, the second worktree and the empty sentence. Each removal made at least one of the 48 assertions fail.
