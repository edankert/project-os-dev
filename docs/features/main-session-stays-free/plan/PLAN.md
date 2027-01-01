---
type: "[[plan]]"
title: "Delivery plan: you can talk to the main session at any time"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
implements: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
related: ["[[One-Main-Agent-Per-Project-2026-12-29]]"]
---

# Delivery plan: you can talk to the main session at any time

## Delivery sequence

1. [[TASK-0241-One-Rule-Says-The-Main-Session-Hands-Over-Long-Work-And-Stays-Free|TASK-0241]]: the rule and the texts that follow it.
2. [[TASK-0242-The-Close-Out-Check-Waits-While-A-Helper-Still-Runs|TASK-0242]]: the close-out check waits while a helper runs.
3. [[TASK-0243-The-Main-Session-Is-Warned-When-It-Starts-Editing-Code-Itself|TASK-0243]]: the warning. Its message repeats the rule from step 1.
4. A local commit in project-os and one in project-os-dev. No push and no sync.
5. **The owner's go-ahead.** He looks at the return times of FEAT-0045 in the cockpit first. The sync then takes FEAT-0045 and this feature to every project together.
6. The owner runs [[TST-0060-You-Get-An-Answer-Quickly-While-Helpers-Work|TST-0060]] in a synced repo; then the independent review.
7. One week after the sync, the measurement in the feature note is repeated.

## Dependencies

- **Hard:** TASK-0243 needs the wording from TASK-0241.
- **Soft:** all three tasks edit `HOOKS.md`, so one implementer at a time.
- **All three go out in one sync.** With the rule alone, the close-out check would still block the stop the rule asks for.

## Later option: a check for the one-writer rule

Not in this step. [[ADR-0003]] would have to change first, because it says project-os does not coordinate agents.

- **Cheap, but after the fact.** The Stop input lists each running sub-agent with its `agent_type`. A Stop hook could see two running `implementer` or `closer` helpers and say so. It cannot tell whether a `general-purpose` helper writes.
- **Before the hand-over, not reliable yet.** The documentation gives `background_tasks` to Stop and SubagentStop hooks only, so a hook on the hand-over itself cannot see what runs. It would need a marker written at SubagentStart and removed at SubagentStop. The documentation does not say whether SubagentStop fires for a helper that is stopped by hand, so a marker could stay behind and hold back every later writer.

Source: https://code.claude.com/docs/en/hooks.md, read 2026-12-29.
