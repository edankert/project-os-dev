---
type: "[[change]]"
id: CHG-20261229-The-Agent-Is-Reminded-To-Revise-Its-Estimate
title: "The agent is reminded to revise its estimate when a helper or a task finishes"
status: merged
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[TASK-0245-The-Agent-Is-Reminded-To-Revise-Its-Estimate-When-A-Task-Finishes]]"]
commit: ""
pr: ""
impacts: ["tools/scripts/estimate.py","tools/adapters/claude-code/hooks/estimate-reminder.sh","tools/adapters/claude-code/hooks.json",".claude/settings.json","tools/instructions/HOOKS.md","tools/instructions/ESTIMATES.md","tools/adapters/claude-code/ADAPTER.md",".project-os/estimates/","PROJECT_OS_ESTIMATE_REMINDER"]
platforms: []
issues: []
features: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
reviewed_by: ""
review_date: ""
review_verdict: ""
related: ["[[TASK-0245-The-Agent-Is-Reminded-To-Revise-Its-Estimate-When-A-Task-Finishes]]","[[TST-0061-The-Agent-Is-Reminded-To-Revise-Its-Estimate-When-Work-Finishes]]"]
---

# The agent is reminded to revise its estimate

## Summary

An agent on a long job is now asked to correct its return time each time a part is finished. The line above the prompt and the cockpit then show a time the agent has looked at recently.

## What changed

- **A new reminder.** When a background helper finishes, or the main session sets a task note to `done`, the model gets one sentence with the saved time, how long ago it was saved, and how to revise it.
- **When it stays quiet.** Without an open estimate, in a sub-agent, within two minutes of a save or of the last reminder, and on your own prompts.
- **Turning it off.** `PROJECT_OS_ESTIMATE_REMINDER=0` in `.claude/settings.json` `env`.
- **A new file.** `.project-os/estimates/<session id>.reminded` holds when the reminder last spoke.
- **Settings.** `estimate-reminder.sh` is registered for `UserPromptSubmit` and for `PostToolUse` on `Write|Edit`. After a sync, `generate-adapters.py --install-hooks` adds it to a repo.

## What you may notice

- The agent says a new time, or that the old one still holds, more often during a long job.
- No repo has this change yet. It is not pushed and not synced, until you have looked at the return times in the cockpit.

## Impact

- No screen changed. The cockpit's reader of the estimate file needs no change.

## Verification

- Template, 2026-12-29: `test-handover.sh` 201 assertions, `test-hooks.sh` 138, `test-estimate.sh` 86, `test-word-budgets.sh` 3, `test-writing-rules.sh` 7, `test-drift-checks.sh` 10 and `test-codex-adapter.sh` 16 tests, all with 0 failures. Plugin tests: 70 pass, 0 fail. `generate-adapters.py --check` reports all 75 artifacts current.
- Live, Claude Code 2.1.358, headless sessions in scratch folders: the reminder reached the main session when a background helper finished and not the helper.
- Not checked: a Code Mode session, an interactive terminal, a real workflow. The independent review of FEAT-0045 is still to come.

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
- snapshot: not-applicable

## Follow-ups
- [ ] Commit in project-os with the hook's executable bit set.
- [ ] The owner looks at the return times in the cockpit, then push project-os and sync.
