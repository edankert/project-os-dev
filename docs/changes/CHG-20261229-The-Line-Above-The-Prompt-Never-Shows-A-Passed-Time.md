---
type: "[[change]]"
id: CHG-20261229-The-Line-Above-The-Prompt-Never-Shows-A-Passed-Time
title: "The line above the prompt never shows a passed time, and a finished estimate records waiting, a stop and the model"
status: merged
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[TASK-0244-The-Estimate-History-Leaves-Out-Waiting-And-Marks-A-Stopped-Job]]"]
commit: "project-os b6ef95d"
pr: ""
impacts: ["tools/scripts/estimate.py","tools/instructions/ESTIMATES.md","tools/instructions/HOOKS.md","tools/adapters/claude-code/ADAPTER.md","tools/adapters/claude-code/plugin/hooks/register.ts",".project-os/estimates/"]
platforms: []
issues: []
features: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
reviewed_by: ""
review_date: ""
review_verdict: ""
related: ["[[TASK-0244-The-Estimate-History-Leaves-Out-Waiting-And-Marks-A-Stopped-Job]]","[[TST-0055-The-Estimate-Script-Saves-Revises-And-Finishes-A-Time]]","[[CHG-20261229-An-Agent-Says-When-It-Will-Need-You-Again]]"]
---

# The line above the prompt never shows a passed time

## Summary

The line above the Claude Code prompt no longer shows a time that has gone by as one still to come. The record of past estimates now says how long a turn waited for you, whether you stopped it, and which model ran.

## What changed

- **The text on the line.** Between the expected and the latest time it reads "any moment, by 15:10". After the latest time it reads "12 min over, was 14:40". From two hours past the expected time it reads "overdue, was Tue 14:40". A time on another day names the day.
- **The history line.** Each line in `history.jsonl` has three new keys: `waited`, `stopped` and `model`. `waited` and `model` are `null` when they are not known.
- **A stopped turn.** A turn stopped with Esc now closes its estimate, so the next estimate starts fresh.
- **A new file.** The plugin writes the waits it sees to `.project-os/estimates/<session id>.watch`.

The estimate file stays at format version 1, so the cockpit's reader needs no change.

## What you may notice

- No repo has this change yet. It is committed in project-os, not pushed and not synced, until you have looked at the return times in the cockpit.
- A permission prompt from a background helper is counted as waiting while a main turn runs.

## Impact

- No screen changed: this repository has no screens. The change is a script, two rule files and the Claude Code adapter with its tests.

## Verification

- Template, 2026-12-29: `test-estimate.sh` 86 assertions, `test-handover.sh` 153, `test-hooks.sh` 136 and `test-word-budgets.sh` 3, all with 0 failures. Plugin tests: 70 pass, 0 fail. `generate-adapters.py --check` reports all 75 artifacts current.
- Live, Claude Code 2.1.358, a headless session in a scratch repo: a question answered after 66 seconds gave `waited: 1.1`, and a job interrupted at a permission prompt gave `stopped: true`.
- Not checked: an interactive terminal, and an older Claude Code. The independent review of FEAT-0045 is still to come.

## Documentation Coverage (All Types Considered)

- features: updated
- requirements: not-applicable
- tasks: updated
- issues: not-applicable
- tests: updated
- workflows: not-applicable
- decisions: not-applicable
- risks: not-applicable
- changes: new
- snapshot: updated

## Follow-ups
- [ ] The owner looks at the return times in the cockpit, then push project-os and sync.
- [ ] The owner runs TST-0054; then the independent review of FEAT-0045.
