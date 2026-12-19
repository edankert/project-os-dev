---
type: "[[task]]"
id: TASK-0220
aliases: ["TASK-0220"]
title: "A terminal can turn off the project line with PROJECT_OS_NO_LINE; the wrong-model warning, the close-out marker and the CI fetch stay"
status: done
phase: ""
owner: user:edwin
created: 2026-10-24
updated: 2026-10-24
source: ["[[project-os-cockpit#FEAT-0162-The-Strip-Above-The-Terminal-Says-Where-The-Project-Stands]], decision 2", "project-os-cockpit TASK-0685"]
parent: "[[FEAT-0041-Project-Os-Mod]]"
effort: "S"
due: ""
depends: []
blocks: []
related: ["[[TASK-0202-The-Project-Line-Above-The-Prompt]]", "[[REFERENCE-PROJECT-LINE-CONTRACT]]"]
tests: []
---

# A terminal can turn off the project line

In a cockpit terminal, the facts on the project line now sit in the strip above the terminal instead (project-os-cockpit FEAT-0162). Edwin decided on 2026-10-24 to "hide the whole line in cockpit terminals". The cockpit must not reach into project-os's drawing to do that, so project-os gains a switch it names and documents, and the cockpit's shell sets it.

## Definition of Done

- [x] With `PROJECT_OS_NO_LINE` set to a non-empty value in the session's environment, the plugin draws no `project-os:line` Box. What is beneath is returned unchanged, so a segment another plugin drew is drawn alone, as when project-os is not loaded.
- [x] The wrong-model warning row is still drawn, alone, and still added to the model's context.
- [x] The close-out marker (HC-006) is still left when a turn that ran a tool changed the tree.
- [x] Between turns the plugin still runs `ci-status.py --max-age 300`, because other readers use `.project-os/ci/latest.json`. It no longer runs the routing hint, `test-status.py --segment` or the validator for the line, which nothing would show.
- [x] Plugin tests: no line with the switch set; the warning row still drawn; `ci-status.py` still run and `validate-docs.sh` not run; the line drawn as before with the switch unset or empty.
- [x] `tools/adapters/claude-code/ADAPTER.md` describes the switch under "What the plugin does" and in "The project line". The variable's name does not mention the cockpit.

## Notes

- The name follows `PROJECT_OS_NO_CACHE`. Any non-empty value turns the line off; an empty one leaves it on, so `PROJECT_OS_NO_LINE=` in a profile does nothing surprising.
- The switch is read once per load. A process's environment does not change, and the drawing must not ask for it each time.
- **Done 2026-10-24** in project-os `3e12a76`. Plugin tests: 33 pass on Claude Code 2.1.310; making the switch never turn the line off fails three, and removing the CI fetch from the switched-off path fails one. Seen live: no line with the variable set, the line unchanged with it empty, the wrong-model warning alone with it set.
- project-os-cockpit sets it in every terminal its shell starts (TASK-0685).

