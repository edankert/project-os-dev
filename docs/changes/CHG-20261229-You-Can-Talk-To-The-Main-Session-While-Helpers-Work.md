---
type: "[[change]]"
id: CHG-20261229-You-Can-Talk-To-The-Main-Session-While-Helpers-Work
title: "The main session hands long work to a helper and stays free to talk"
status: merged
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
commit: "project-os 1da37df"
pr: ""
impacts: ["tools/instructions/LIFECYCLE.md","tools/instructions/HOOKS.md","tools/adapters/claude-code/hooks/close-out-check.sh","tools/adapters/claude-code/hooks/main-edit-warning.sh","tools/adapters/claude-code/hooks/shared/code-path.sh","tools/adapters/claude-code/hooks/document-first-gate.sh","tools/adapters/claude-code/hooks/handover-reminder.sh","tools/adapters/claude-code/hooks/model-routing-hint.sh","tools/adapters/claude-code/ADAPTER.md","PROJECT_OS_MAIN_EDITS"]
platforms: []
issues: []
features: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
reviewed_by: ""
review_date: ""
review_verdict: ""
related: ["[[TASK-0241-One-Rule-Says-The-Main-Session-Hands-Over-Long-Work-And-Stays-Free]]","[[TASK-0242-The-Close-Out-Check-Waits-While-A-Helper-Still-Runs]]","[[TASK-0243-The-Main-Session-Is-Warned-When-It-Starts-Editing-Code-Itself]]","[[TST-0057-The-Hand-Over-Rule-Is-Stated-Once]]","[[TST-0058-The-Close-Out-Check-Lets-A-Stop-Through-While-A-Helper-Runs]]","[[TST-0059-The-Main-Session-Is-Warned-At-Its-Fourth-Code-Edit]]","[[TST-0060-You-Get-An-Answer-Quickly-While-Helpers-Work]]"]
---

# The main session hands long work to a helper and stays free to talk

## Summary

The template now tells the main session, the one you type into, to hand work over about two minutes to a helper running in the background and then end its turn. You can then ask it something while the work goes on. project-os-dev and the other projects do not have this change yet, because the return times of FEAT-0045 are to be looked at first.

## What changed

- **The rule.** `LIFECYCLE.md`, "Execution", states it. It also says that one helper at a time writes files in a repository. The two-minute limit replaces "ten tool calls".
- **The stop check.** The close-out check lets the main session stop while a sub-agent or workflow runs, and does its whole check at the next stop. A running shell command does not count.
- **A new warning (HC-015).** When the main session's own code edits stop being small, it is told to hand the work over. The edit still goes through. `PROJECT_OS_MAIN_EDITS` sets how many edits are small (3 by default), and `0` turns the warning off.
- **Reminders.** The hand-over reminder and the model-routing hint now say to run the helper in the background and end the turn.

## What you may notice

- After the sync, a session answers sooner while work runs, and comes back by itself when the helper finishes.
- Until then only the template repository has the new hooks installed.

## Impact

- No screen changed: this repository has no screens. The change is instruction text and Claude Code hooks.

## Verification

- Template, 2026-12-29: `test-hooks.sh` 136 assertions, `test-handover.sh` 153, `test-pause-rule.sh` 21, `test-word-budgets.sh` 3, `test-writing-rules.sh` 7, `test-estimate.sh` 56 and `test-drift-checks.sh` 10, all with 0 failures. `test-codex-adapter` passed. Plugin tests: 56 pass, 0 fail. The implementer ran all 49 test scripts, each exit 0.
- `validate-docs.sh --as-committed` passed on `1da37df`.
- Not checked: no live session has run the new hooks. [[TST-0060-You-Get-An-Answer-Quickly-While-Helpers-Work|TST-0060]] has not been run, and the independent review is still to come.

## Risk scan

One trigger applies: a new optional setting, `PROJECT_OS_MAIN_EDITS`. It has a default and nothing requires it. Every session also behaves differently once synced. No existing risk note covers this ([[RISK-0003]] is Codex's hooks, [[RISK-0006]] the plugin), and no new one is opened; FEAT-0046, "Risk scan", gives the reasons. No new dependency, credential or licence.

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
- [ ] The owner looks at the return times of FEAT-0045; then the sync.
- [ ] The owner runs TST-0060; then the independent review of FEAT-0046.
- [ ] Push project-os before project-os-dev: TST-0057 to TST-0059 run scripts in `../project-os`.
- [ ] One week after the sync, repeat the measurement in FEAT-0046.
