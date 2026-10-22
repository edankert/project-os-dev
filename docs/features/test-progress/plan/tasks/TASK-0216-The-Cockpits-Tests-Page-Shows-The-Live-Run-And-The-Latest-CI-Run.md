---
type: "[[task]]"
id: TASK-0216
aliases: ["TASK-0216"]
title: "The cockpit's Tests page shows the run's grid, filled in live, each block linked to its log, and the latest CI run"
status: done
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
related: ["[[project-os-cockpit#FEAT-0157-The-Project-State-Sits-Above-The-Claude-Prompt]]", "[[project-os-cockpit#FEAT-0161]]", "[[project-os-cockpit#TASK-0681]]"]
tests: []
---

# The cockpit's Tests page shows the run's grid, filled in live, each block linked to its log, and the latest CI run

The cockpit's source is project-os-cockpit; the template's `tools/cockpit/` is the copy `release-to-project-os.sh` writes (cockpit REQ-0017). So this task is built there, under its own note in that repo, and released into the template.

## Definition of Done
- [x] The Tests page shows one block per command from `.project-os/runs/latest.json`, in the same states and order as the terminal view, and the failing, timed-out and running commands listed under it — evidence: project-os-cockpit 98ffb90, `src/project_os_cockpit/test_runs.py` and `desktop/src/renderer/test-run.ts`
- [x] The page updates without a reload when the progress file changes — evidence: the `cockpit:test-run` event, seen on `/_events` from a scratch sidecar for a new CI folder and a rewritten run file
- [x] Each block links to that command's log, served by the cockpit — evidence: `GET /api/cockpit/test-run/log`, which serves only a log the current run file names, under `.project-os/runs/`
- [x] The page shows the latest run of each workflow from `.project-os/ci/latest.json` — evidence: `GET /api/cockpit/test-run`, `ci` reading
- [x] With no progress file or no CI file, the page says so in one line — evidence: `tests/test_test_runs.py`, the `absent` and `unreadable` cases
- [x] Tests in the cockpit's suite; the cockpit task note done; released into the template with `release-to-project-os.sh` — evidence: 27 cases in `tests/test_test_runs.py`; cockpit TASK-0681 done; project-os e001738 (`tools/cockpit` takes project-os-cockpit 31b9615), released on Edwin's word on 2026-10-22

## Steps
- [x] Cockpit note in project-os-cockpit
- [x] Server: read, watch, serve the log
- [x] Page: grid and CI
- [x] Tests
- [x] Release into the template

## Notes

Built in project-os-cockpit by a subagent of this session, under cockpit FEAT-0161 and TASK-0681 (commits 80955d1, 98ffb90, d7033c8; change note CHG-20261022-The-Tests-Page-Shows-The-Live-Test-Run-And-The-Latest-CI-Run). Pushed on 2026-10-22.

- **Where the page is.** The Tests page is the desktop app's `~tests` landing (`desktop/src/renderer/renderer.ts`). The sidecar's own browser page has no Tests page and was left alone. The Python server works out what to draw (the header, the symbols, which commands get a row, each workflow's state), so those rules sit in the pytest suite; the TypeScript only places the text.
- **Routes**, both refused to anything but loopback, because a log holds whatever a test printed (cockpit `SECURITY.md`): `GET /api/cockpit/test-run` returns the run and CI readings, each `ok`, `absent` or `unreadable`; `GET /api/cockpit/test-run/log?path=` returns one log as plain text. Logs and CI run links open in the system browser.
- **Live.** A watcher on `.project-os/runs/` and `.project-os/ci/` (not their subfolders, whose logs change on every line) publishes `cockpit:test-run`, with bursts within 0.25 s merged. It looks every 3 s for a folder that has appeared. While a run is live the page also re-fetches every 15 s.
- **Symbols.** The same as `test-status.py`: ■ ✗ ⧗ ? ▶ □, and ‖ for an interrupted command, which `test-status.py` now uses too (project-os 6f31c4f).
- **Tests.** `tests/test_test_runs.py`, 27 cases; removing each guard in turn (the named-log check, the `runs/` containment, the dead-runner check, the version check, the watcher noticing a new folder) failed at least one. Full suite: 2281 passed, 11 skipped, 1 failed. The failure is `test_desktop_build_is_not_stale`: `desktop/dist/` is older than the TypeScript source. `npm run build` in `desktop/` fixes it, but it rewrites the files the running desktop cockpit loads, so it waits for the app's next restart, whose start command (`npm run build && electron .`) runs it anyway.
- **Released into the template on 2026-10-22**, on Edwin's word ("release cockpit"). Before the release, the cockpit took template 6f31c4f and re-copied `validate_docs_bundled.py`, because the cockpit's tests require it to be byte-identical to `tools/scripts/validate-docs.py`, which this feature changed (cockpit 31b9615). project-os e001738 then took the cockpit at 31b9615. The release also carries the cockpit's earlier work since d1df13c, among it FEAT-0157 and FEAT-0159, whose walks are still owed, and ISS-0301, still open.
