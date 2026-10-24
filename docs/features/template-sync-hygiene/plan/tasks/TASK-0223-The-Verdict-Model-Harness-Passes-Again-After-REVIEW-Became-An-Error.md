---
type: "[[task]]"
id: TASK-0223
aliases: ["TASK-0223"]
title: "The verdict-model harness passes again, after the REVIEW rule became an error on 2026-10-23"
status: done
phase: ""
owner: user:edwin
created: 2026-10-24
updated: 2026-10-24
source: ["Found running the template's harnesses for TASK-0222, 2026-10-24"]
parent: "[[FEAT-0037-Every-Repo-Can-Take-The-Template-Again]]"
effort: "XS"
due: ""
depends: []
blocks: []
related: ["[[TASK-0222]]"]
tests: []
---

# The verdict-model harness passes again

`tools/scripts/test-verdict-model.sh` failed two of its 35 assertions from 2026-10-23, with no change to the code. Its two fixtures at `status: passing` have no review fields, and the REVIEW rule (ADR-0011) became an error that day, so the validator exits 1 where the harness expects 0. The failure was in the template, so every repo's CI that runs the harness was affected.

## Definition of Done
- [x] The "stamped" and "manual-fresh" fixtures carry `reviewed_by:` and `review_verdict: approved`, as a test at `passing` must. Evidence: `bash tools/scripts/test-verdict-model.sh` prints 35 assertions, 0 failures (2026-10-24); before, 2 failures with or without TASK-0222's change.
- [x] The stale fixture still fails the gate, so the freshness check is still tested.

## Notes
- Risk scan: no trigger applies.
