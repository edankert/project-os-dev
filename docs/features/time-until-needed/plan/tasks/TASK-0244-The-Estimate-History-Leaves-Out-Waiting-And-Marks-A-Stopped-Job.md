---
type: "[[task]]"
id: TASK-0244
aliases: ["TASK-0244"]
title: "The estimate history leaves out the time spent waiting for you, marks a stopped job, and records the model"
status: done
phase: ""
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["Edwin, 2026-12-29: 'build the three fixes, new wording and the free-for line'"]
parent: "[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"
effort: "M"
due: ""
depends: ["[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]"]
blocks: []
related: ["[[project-os-cockpit#FEAT-0189-The-Cockpit-Shows-When-Each-Project-Will-Need-You-Again]]"]
tests: ["[[TST-0055-The-Estimate-Script-Saves-Revises-And-Finishes-A-Time]]"]
---

# The estimate history can be learned from

Each finished estimate adds one line to `history.jsonl`, so that agents can later learn how far off they are. Today that line is wrong in three cases. The time a permission prompt waited for Edwin counts as work. A job stopped with Esc stays open until the session's next turn ends, and that turn's estimate is saved as a revision of it. The model is not recorded, though it decides the speed.

> [!quote] Edwin, 2026-12-29, after the review of FEAT-0189
> build the three fixes, new wording and the free-for line

This is the third of the three fixes. The other two, the wording and the "Free for" line are in the cockpit: TASK-0850 to TASK-0852 there.

## Definition of Done

- [x] A history line has `waited`: the minutes the main session's turn stood still for the person, such as on a permission prompt or a question dialog. `minutes` keeps its meaning, the whole time. `waited` is `null` when it was not measured, never a false 0.
- [x] A turn stopped with Esc closes the estimate, and its history line has `"stopped": true`. The next estimate starts fresh.
- [x] A history line has `model`, or `null` when it is not known.
- [x] The changes to the files are additions, so format version 1 stands and the cockpit's reader needs no change. `ESTIMATES.md` states the new keys and drops the known limits that are gone.
- [x] `--segment` never shows a time that has passed: between the expected and the latest time it prints `any moment, by 15:10`, and after it `12 min over, was 14:40`. A time on another day names the day. This is the same defect as on the cockpit's cards.
- [x] `HOOKS.md` and `ADAPTER.md` state what the plugin does now. The calls keep a timeout, and a failure leaves the turn as it is today.
- [x] Tests: `test-estimate.sh` and the plugin tests cover each line above.
- [x] Committed in project-os (`b6ef95d`). Pushed, and synced to all 26 repos, on 2026-12-29 after Edwin had looked at the return times in the cockpit: "the cards look right, push it and sync the other projects".

## Notes

- Claude Code fires no Stop for Esc. The cockpit's own plugin sees it (`project-os-cockpit: desktop/plugin/claude-code/hooks/register.ts`, TASK-0659 there); check whether the same way works in the template's plugin.
- If waiting cannot be measured reliably from the plugin, write `null`, say so in this note and leave the box open. Do not guess.
- Correcting an agent's estimate from past jobs is not part of this. It needs about 20 finished jobs first.

## Outcome

Built on 2026-12-29 in project-os and committed there as `b6ef95d`. `test-estimate.sh` passes with 86 assertions, the plugin tests 70 of 70, `test-handover.sh` 153, `test-hooks.sh` 136, `test-word-budgets.sh` 3, and `generate-adapters.py --check` reports all 75 artifacts current. Each new rule was removed in a copy to see a test fail.

Live check on Claude Code 2.1.358, in a scratch repo with a headless (`-p`) session and the changed plugin. A question dialog answered after 66 seconds gave `waited: 1.1` of 1.1 minutes. A job interrupted during a permission prompt gave `stopped: true`, `waited: 0.7` and the model. An interactive terminal was not tried: `session.state` and Esc there rest on Claude Code's own type definitions and the cockpit's TASK-0659.

How it works: the plugin times the main turn's waits from `session.state` and writes them to `.project-os/estimates/<session id>.watch` with `estimate.py --watch`. `--finish` reads that file, so a job the agent finishes itself is measured too. A turn that completes as aborted is finished with `--stopped`. `ESTIMATES.md` states the rest.

Readings chosen:

- "12 min over" counts from the expected time, so it adds up with "was 14:40". It shows only after the latest time.
- From two hours over, the text is `overdue, was Tue 14:40`, always with the day, and the plugin stops re-reading it. The note does not ask for this; it is what keeps the re-reading from going on for ever.
- A dialog the person opened themselves (`dialog open`) is not counted as waiting.
- A turn interrupted for another reason than Esc, such as a refused permission, also counts as stopped.

The first push failed CI. `session.state` arrived in Claude Code 2.1.333, and the workflow tested the plugin on 2.1.330, which refuses to load a module that names an unknown event. Fixed in project-os `7f34102`: the workflow and `plugin.json` name 2.1.358, and the job uses Node 22. CI is green on that commit. The plugin therefore needs 2.1.333 or newer.

Limits: a permission prompt from a background helper counts while a main turn runs, although that turn may not be standing still. A Claude Code without the `session.state` event would give `waited: null`, or might not load the module at all; no older version was tried.
