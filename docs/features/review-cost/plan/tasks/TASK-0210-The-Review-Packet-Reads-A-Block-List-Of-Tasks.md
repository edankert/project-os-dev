---
type: "[[task]]"
id: TASK-0210
aliases: ["TASK-0210"]
title: "review-packet.py reads a feature's tasks written as a block list, so its packet holds the commits that name only a task"
status: done
phase: ""
owner: user:edwin
created: 2026-10-21
updated: 2026-10-21
source: ["Found 2026-10-21 by both independent reviewers of project-os-cockpit FEAT-0157 and FEAT-0159: each packet left out the commits holding the feature's main code"]
parent: "[[FEAT-0034-A-Review-Costs-What-The-Change-Is-Worth]]"
effort: "XS"
due: ""
depends: []
blocks: []
related: ["[[FEAT-0041-Project-Os-Mod]]"]
tests: []
---

# The review packet reads a block list of tasks

`review-packet.py` finds a feature's commits by the IDs in their subjects: the feature's and its tasks'. It reads the tasks from the note's `tasks:` field with a pattern that sees only the field's own line. `sync-snapshot.py` writes that field as a block list, one task per line beneath it. So the script saw no tasks, and a commit whose subject named only tasks was left out.

On 2026-10-21 this left out project-os-cockpit `a204091` from FEAT-0157's packet (about 300 lines of the plugin) and `1072111` and `ba33244` from FEAT-0159's (the plugin's permission hook, the ask routes and the shell's answer handler). All four reviewers had to follow tests into the code the packet did not show.

## Definition of Done

- [x] `fm_ids` reads a field written inline (`tasks: ["[[TASK-1]]"]`) and as a block list (`tasks:` then `  - "[[TASK-1]]"` lines).
- [x] A test in `test-review-packet.sh` builds a feature with a block list of tasks and a commit naming only a task, and the packet lists that commit. It fails with the old pattern.
- [x] Rerun on FEAT-0157 in project-os-cockpit, the packet lists `a204091`.

## Result

Fixed in project-os ca2a22d, synced here and into project-os-cockpit. The new case in `test-review-packet.sh` passes (32 assertions) and fails with the old `fm_ids`. Rerun on project-os-cockpit FEAT-0157, the packet lists `a204091`.
