---
type: "[[change]]"
id: CHG-20261222-The-Subagents-Run-On-Opus-5-6-And-Sonnet-5-6
title: "The five subagents run on Opus 5.6 and Sonnet 5.6"
status: merged
owner: user:edwin
created: 2026-12-22
updated: 2027-01-01
source: ["[[TASK-0238-The-Subagents-Run-On-Opus-5-6-And-Sonnet-5-6]]"]
commit: "project-os e330551"
pr: ""
impacts: ["tools/scripts/generate-adapters.py", "tools/scripts/test-handover.sh", "tools/adapters/claude-code/ADAPTER.md", ".claude/agents/", ".claude/project-os-routing.json"]
platforms: []
issues: []
features: ["[[FEAT-0039-Opus-5-5-Prompting-Guide-Conformance]]"]
reviewed_by: ""
review_date: ""
review_verdict: ""
related: ["[[TASK-0156]]"]
---

# The five subagents run on Opus 5.6 and Sonnet 5.6

## Summary

A project-os repo now hands its planning, review and implementation work to Opus 5.6, and its close-out and bulk reading to Sonnet 5.6. Before this the five generated subagents ran on the 5.5 models. Decided on 2026-12-22, for the template and for both the Opus and the Sonnet pins.

| Subagent | Was | Now |
|---|---|---|
| `planner`, `independent-reviewer`, `implementer` | `claude-opus-5-5` | `claude-opus-5-6` |
| `closer`, `scout` | `claude-sonnet-5-5` | `claude-sonnet-5-6` |
| `implementer` when the main session runs Opus | `claude-sonnet-5-5` | `claude-sonnet-5-6` |

What someone using a repo notices:

- **The new models run from the next session.** A session that was already open keeps the agent definitions it started with.
- **Every repo already has the change.** The 26 repos under `~/Dev/repos` that sync from the template were synced from project-os `e330551` on 2026-12-22. Each sync updated three template files and regenerated `.claude/agents/` and `.claude/project-os-routing.json`. On that day the syncs were not committed in those repos.
- **The cost figures are older than the pins.** The pins came from two cost measurements on the 5.5 models in project-os-cockpit (`docs/reference/model-routing-benchmark-2026-11-20.md` and `docs/reference/model-routing-opus-in-front-2026-11-21.md`). Neither was repeated on the 5.6 models.

Checked on 2026-12-22: `tools/scripts/test-handover.sh` passes in the template with 98 assertions and 0 failures, `test-codex-adapter.sh` passes, and the `validate-docs` run on `e330551` is green (run 51020878793).

## Impact

- No screen changed: the change is which model a generated subagent runs on, set in the generator and the files it writes.

## Documentation Coverage (All Types Considered)

- features: not-applicable
- requirements: not-applicable
- tasks: new
- issues: not-applicable
- tests: updated
- workflows: not-applicable
- decisions: not-applicable
- risks: not-applicable
- changes: new
- snapshot: updated

## Follow-ups
- [ ] Commit the sync in each repo, once approved. On 2027-01-01 it was committed in 12 of them.
