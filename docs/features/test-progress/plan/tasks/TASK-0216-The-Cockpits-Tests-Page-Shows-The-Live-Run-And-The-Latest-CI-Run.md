---
type: "[[task]]"
id: TASK-0216
aliases: ["TASK-0216"]
title: "The cockpit's Tests page shows the run's grid, filled in live, each block linked to its log, and the latest CI run"
status: backlog
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
parent: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
effort: "M"
due: ""
depends: ["[[TASK-0211-The-Runner-Writes-A-Progress-File-And-One-Log-Per-Command]]", "[[TASK-0214-CI-Results-Are-Fetched-And-Named-At-Session-Start-And-After-A-Push]]"]
blocks: []
related: ["[[project-os-cockpit#FEAT-0157-The-Project-State-Sits-Above-The-Claude-Prompt]]"]
tests: []
---

# The cockpit's Tests page shows the run's grid, filled in live, each block linked to its log, and the latest CI run

The cockpit's source is project-os-cockpit; the template's `tools/cockpit/` is the copy `release-to-project-os.sh` writes (cockpit REQ-0017). So this task is built there, under its own note in that repo, and released into the template.

## Definition of Done
- [ ] The Tests page shows one block per command from `.project-os/runs/latest.json`, in the same states and order as the terminal view, and the failing, timed-out and running commands listed under it.
- [ ] The page updates without a reload when the progress file changes, through the cockpit's watcher and its live events.
- [ ] Each block links to that command's log, served by the cockpit.
- [ ] The page shows the latest run of each workflow from `.project-os/ci/latest.json`, with its failing test IDs and a link to the run.
- [ ] With no progress file or no CI file, the page says so in one line and shows the rest as before.
- [ ] Tests in the cockpit's suite; the cockpit task note done; released into the template with `release-to-project-os.sh`.

## Steps
- [ ] Cockpit note in project-os-cockpit
- [ ] Server: read, watch, serve the log
- [ ] Page: grid and CI
- [ ] Tests
- [ ] Release into the template

## Notes

Filled in as the work lands.
