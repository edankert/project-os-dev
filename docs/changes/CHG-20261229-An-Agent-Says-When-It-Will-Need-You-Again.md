---
type: "[[change]]"
id: CHG-20261229-An-Agent-Says-When-It-Will-Need-You-Again
title: "An agent says when it will need you again, as a clock time with a range"
status: merged
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
commit: "project-os ff8b5ab"
pr: ""
impacts: ["tools/scripts/estimate.py","tools/instructions/ESTIMATES.md","tools/instructions/LIFECYCLE.md","tools/adapters/claude-code/plugin/hooks/register.ts","tools/adapters/claude-code/hooks/handover-reminder.sh",".project-os/estimates/"]
platforms: []
issues: []
features: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
reviewed_by: ""
review_date: ""
review_verdict: ""
related: ["[[TASK-0239-An-Agent-States-And-Saves-When-It-Will-Need-You-Again]]","[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]","[[TST-0054-An-Agent-Says-When-It-Will-Need-You-Again-And-Keeps-The-Time-Current]]","[[TST-0055-The-Estimate-Script-Saves-Revises-And-Finishes-A-Time]]","[[TST-0056-The-Hand-Over-Reminder-Names-The-Estimate-Script-When-No-Time-Is-Saved]]","[[project-os-cockpit#FEAT-0189-The-Cockpit-Shows-When-Each-Project-Will-Need-You-Again]]"]
---

# An agent says when it will need you again

## Summary

At the start of a turn it expects to take over about five minutes, an agent now says when you are needed again, as a clock time with a range. It corrects the time as the work goes on. The line above the Claude Code prompt shows it, for example "back ~14:40".

## What changed

- **The script.** `tools/scripts/estimate.py` saves the time in one file per session under `.project-os/estimates/`, and keeps a history line when the estimate finishes.
- **The rule.** `LIFECYCLE.md`, "Execution", states it in short. The new `ESTIMATES.md` holds the file format and the details.
- **The end of the turn.** The project-os mod closes the estimate, unless a background task is still running or another hook blocked the stop.
- **The reminder.** The hand-over reminder names `estimate.py` when the session has no open estimate.

## What you may notice

- A session that was already open does not follow the new rule until it is restarted.
- The repos synced on 2026-12-29 are project-os-dev and project-os-cockpit. Other repos get the change at their next sync.
- The time is the end of the turn. A permission prompt halfway needs you earlier.

## Impact

- No screen changed: this repository has no screens. The change is a script, two rule files and the Claude Code adapter; the cockpit's cards are recorded in project-os-cockpit.

## Verification

- Template, 2026-12-29: `test-estimate.sh` 56 assertions, `test-handover.sh` 105, `test-drift-checks.sh` 10, `test-word-budgets.sh` 3, `test-pause-rule.sh` 16 and `test-writing-rules.sh` 7, all with 0 failures. Plugin tests: 56 pass, 0 fail, on Claude Code 2.1.358.
- Not checked: the pinned Claude Code 2.1.330, and a live session. [[TST-0054-An-Agent-Says-When-It-Will-Need-You-Again-And-Keeps-The-Time-Current|TST-0054]] has not been run, and the independent review is still to come.

## Documentation Coverage (All Types Considered)

- features: updated
- requirements: not-applicable
- tasks: updated
- issues: not-applicable
- tests: new
- workflows: not-applicable
- decisions: not-applicable
- risks: not-applicable
- changes: new
- snapshot: updated

## Follow-ups
- [ ] The owner runs TST-0054; then the independent review of FEAT-0045.
- [ ] Push project-os before project-os-dev: TST-0055 and TST-0056 run scripts in `../project-os`.
