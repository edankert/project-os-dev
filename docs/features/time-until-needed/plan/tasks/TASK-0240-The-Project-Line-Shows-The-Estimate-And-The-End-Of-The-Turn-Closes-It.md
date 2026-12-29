---
type: "[[task]]"
id: TASK-0240
aliases: ["TASK-0240"]
title: "The project line shows when you are needed again, the end of the turn closes the estimate, and the hand-over reminder asks for a missing one"
status: done
phase: ""
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
parent: "[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"
effort: "M"
due: ""
depends: ["[[TASK-0239-An-Agent-States-And-Saves-When-It-Will-Need-You-Again]]"]
blocks: []
related: ["[[FEAT-0041-Project-Os-Mod]]", "[[TASK-0220-A-Terminal-Can-Turn-Off-The-Project-Line]]"]
tests: ["[[TST-0055-The-Estimate-Script-Saves-Revises-And-Finishes-A-Time]]", "[[TST-0056-The-Hand-Over-Reminder-Names-The-Estimate-Script-When-No-Time-Is-Saved]]"]
---

# The project line shows the estimate and the end of the turn closes it

Connects `estimate.py` to a Claude Code session: the project-os mod draws the time and closes the estimate, and the hand-over reminder asks for one when there is none.

## Definition of Done

- [x] In `tools/adapters/claude-code/plugin/hooks/register.ts`, the project line shows what `estimate.py --segment` prints. It is read in the background, never while drawing, and nothing shows when it prints nothing.
- [x] When the main session's turn ends, the mod runs `estimate.py --finish` only when the Stop input's `background_tasks` holds no running task and no other hook blocked the stop. Otherwise the estimate stays open.
- [x] `PROJECT_OS_NO_LINE` turns off only the drawing. The estimate is still finished.
- [x] The call has a timeout, and a failure leaves the turn ending as it does today.
- [x] `handover-reminder.sh` (HC-013) also names `estimate.py` when the session has no open estimate. It stays plain bash, with no Python and no jq, and still fails open.
- [x] `HOOKS.md` (HC-013) and `ADAPTER.md` ("What the plugin does") state both changes.
- [x] Plugin tests: the segment drawn; finished at a normal stop; not finished while a background task runs; finished when the listed tasks have all ended; not finished for a blocked stop; finished with `PROJECT_OS_NO_LINE` set. The reminder's tests in `test-handover.sh` cover an open, a finished and a missing estimate.
- [x] A change note in this repo. Evidence: [[CHG-20261229-An-Agent-Says-When-It-Will-Need-You-Again]].

## Notes

- The mod's `classic.Stop` handler does its work before `next(e)`, so before the other Stop hooks run. Whether the stop was blocked is known only from what `next(e)` returns, so the finish comes after it.
- Check on the pinned Claude Code version that `background_tasks` reaches `classic.Stop`, and which `status` values mean a task is still running. Decide what a missing key means and test it.
- This task changes the template's `test-handover.sh`; project-os-dev's copy follows at the sync.

## Outcome

Built in the template: the project line starts with the estimate and the end of the turn closes it (`register.ts`), the hand-over reminder names `estimate.py`, and `HOOKS.md` and `ADAPTER.md` say so. Plugin tests: 56 pass, 0 fail. `test-handover.sh`: 105 assertions, 0 failures. Committed in project-os `ff8b5ab` on 2026-12-29, not pushed.

- A `background_tasks` entry counts as running unless its `status` is `completed`, `failed`, `killed`, `stopped` or `cancelled`. A missing field means nothing is running. Claude Code's type declarations describe the list as running and pending tasks.
- A stop counts as blocked when a hook blocks it or adds context, unless a hook ends the session.
- The plugin tests ran on Claude Code 2.1.358. The pinned 2.1.330 is not installed on this machine, so neither the tests nor `background_tasks` were checked on it, and no live session was run.
