---
type: "[[test]]"
id: TST-0055
aliases: ["TST-0055"]
title: "The estimate script saves, revises and finishes a time"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[TASK-0239-An-Agent-States-And-Saves-When-It-Will-Need-You-Again]]", "[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]"]
scope: feature
level: system
entrypoint: "bash ../project-os/tools/scripts/test-estimate.sh"
command: "bash ../project-os/tools/scripts/test-estimate.sh"
last_verified: ""
covers: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
issues: []
tasks: ["[[TASK-0239-An-Agent-States-And-Saves-When-It-Will-Need-You-Again]]", "[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
related: []
---

# The estimate script saves, revises and finishes a time

## Purpose

This test proves what `estimate.py` writes and prints: the saved file, a revision, the finish with its history line, and the short text the project line shows.

## Procedure

- Run `bash ../project-os/tools/scripts/test-estimate.sh` from the repo root.

## Expected results

- The script exits zero with 0 failures. On 2026-12-29 it ran 56 assertions.

## Adequacy (who verifies this test?)

- The implementer removed or altered the new guards one at a time on 2026-12-29, and each made a test fail, except the `.catch` on the finish call in the plugin. The plugin's own part (the project line, and the finish at the end of a turn) is tested by `claude plugin test tools/adapters/claude-code/plugin` in the template, 56 passed on 2026-12-29. This command does not run it.
