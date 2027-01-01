---
type: instruction
id: INSTR-HANDOFF
status: active
owner: group:maintainers
created: 2026-01-29
updated: 2027-01-01
tags: [instructions, handoff]
---

# Handoff and recovery

Use this when work may stop unexpectedly or another agent/session picks it up.

The durable handoff surface is the snapshot plus the notes; anything a successor needs must be written there. The snapshot holds no coordination state (`SNAPSHOT.md`, "Team model").

## Before stopping work (handoff checklist)
1. Update `SNAPSHOT.yaml`'s curated fields (membership, relationships); statuses and metrics are derived (`LIFECYCLE.md`, "Mandatory Automated Documentation").
2. Set/clear `focus` appropriately — an empty `focus` means "no work in flight", so leave it set only if work genuinely continues.
3. Record what is in flight in the active task/issue note: what was done, what is next, and any blocker (a brief "Next Actions" section).
4. Ensure uncommitted work is described somewhere durable (task note or `CHG-*`), since the working tree is not part of the handoff surface.
5. Record the approaches you tried and set aside, each with the reason it was closed, in the task note's `## Notes` section. Reason: a successor who inherits only the position re-explores every closed path.
6. Record constraints and user decisions in plain words, in the same section or in the decision callout `DECISIONS.md` describes, with every number, limit, condition and exception they carry (`WRITING.md`, "No words of a person"). Reason: a loose summary is where a constraint quietly loosens.

## Recovery checklist
1. Start from the orientation the session-start hook printed (`python3 tools/scripts/snapshot-slice.py` prints it again): `focus`, in-flight statuses, and `updated`.
2. Run `tools/skills/snapshot-sync/SKILL.md` to reconcile notes vs snapshot, then `bash tools/scripts/validate-docs.sh` to find drift mechanically.
3. Inspect the working tree (`git status`, `git log`) and recent `docs/changes/` notes to see what actually landed.
4. Resume from the focused item's "Next Actions", or pick the next item by status if `focus` is empty.

## A goal ends at the hand-over
A Claude Code `/goal` has a separate checker. After every turn, it reads the goal's condition and keeps the session going until the condition holds. If the condition needs a step only the person can do, such as a manual walk, an acceptance or a decision, the checker never passes. The session then loops, one short turn after another, until the person clears the goal.

1. Word a goal so an agent can meet it, ending at the hand-over. For example: "PHASE-047's tasks are done, the automated suites pass, and the manual checks are handed to the owner."
2. When a goal is set, read its condition for steps only the person can do. If it has one, say so before starting, and suggest wording like the example above.
3. When only the person's input remains, say so once. List what is left, one decision per item, and say that `/goal clear` ends the goal; a bare `/goal` does not. Answer each later check in one line.
4. Before listing what waits on the person, check what they have already answered: the notes, and the cockpit's open cards if the project has one.

Reason: on 2026-10-30, a project-os-cockpit goal, "implement and test phase-0018 fully", counted the owner's manual walks as part of "test". It looped for hours after the agent's work was done, and the same question was put and answered eight times.
