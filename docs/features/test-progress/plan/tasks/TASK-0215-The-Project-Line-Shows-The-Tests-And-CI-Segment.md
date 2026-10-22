---
type: "[[task]]"
id: TASK-0215
aliases: ["TASK-0215"]
title: "The project-os mod's line above the prompt ends with the tests and CI segment, read in the background"
status: done
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
parent: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
effort: "S"
due: ""
depends: ["[[TASK-0213-A-Terminal-View-And-A-Status-Line-Segment-Read-The-Progress-File]]", "[[TASK-0214-CI-Results-Are-Fetched-And-Named-At-Session-Start-And-After-A-Push]]"]
blocks: []
related: ["[[FEAT-0041-Project-Os-Mod]]", "[[REFERENCE-PROJECT-LINE-CONTRACT]]"]
tests: []
---

# The project-os mod's line above the prompt ends with the tests and CI segment, read in the background

A project-level `statusLine` would replace the user's own, so the template never sets one. The project-os mod already draws a line above the prompt in every synced repo; this task puts the segment on it, so a synced repo shows the tests and CI state with nothing configured.

## Definition of Done
- [x] The mod's background refresh runs `ci-status.py --max-age 300` and then `test-status.py --segment`, and puts the segment at the end of the project line. A failure leaves it out.
- [x] While a test run is in progress the mod re-reads the segment every few seconds, and stops when the run ends.
- [x] ADAPTER.md says why there is no `statusLine` setting, and gives the one line a user adds to their own status line to show the segment.
- [x] `claude plugin test` passes, with a case for the segment on the line.

## Steps
- [x] register.ts
- [x] Plugin test
- [x] ADAPTER.md

## Notes

Built in project-os 22ed25e. `tests: []`: the plugin's tests run with `claude plugin test` in the template's CI, as FEAT-0041's did.

- `claude plugin test tools/adapters/claude-code/plugin`: 28 pass on Claude Code 2.1.308. Five are new: the segment ends the line, a failed or empty segment is left out, session start draws it after running `ci-status.py --max-age 300 --quiet`, a long tool call re-reads it, and with no tool running and no run in progress nothing is re-read.
- With the poll removed from `tool.call`, "during a long tool call the segment is re-read" fails. Two traps found on the way: the harness loads its own copy of the module, so a test cannot shorten the interval, and the two poll tests wait out the real three seconds. The refresh also polls only when the segment shows a running run, or it would have hidden the missing tool-call poll.
- `claude plugin validate` gives the same warnings before and after this change.
- ADAPTER.md, "Tests and CI on the status line", explains why there is no `statusLine` setting and gives the snippet; it was run against your-trainer and printed `CI ✗ link-check, iOS Tests, Android Tests cc90d5a`.
