---
type: "[[task]]"
id: TASK-0215
aliases: ["TASK-0215"]
title: "The project-os mod's line above the prompt ends with the tests and CI segment, read in the background"
status: backlog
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
- [ ] The mod's background refresh runs `ci-status.py --max-age 300` and then `test-status.py --segment`, and puts the segment at the end of the project line. A failure leaves it out.
- [ ] While a test run is in progress the mod re-reads the segment every few seconds, and stops when the run ends.
- [ ] ADAPTER.md says why there is no `statusLine` setting, and gives the one line a user adds to their own status line to show the segment.
- [ ] `claude plugin test` passes, with a case for the segment on the line.

## Steps
- [ ] register.ts
- [ ] Plugin test
- [ ] ADAPTER.md

## Notes

Filled in as the work lands.
