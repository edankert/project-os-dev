---
type: "[[change]]"
id: CHG-20261022-A-Test-Run-Can-Be-Watched-And-A-Red-CI-Run-Is-Named
title: "A test run can be watched while it runs, a timed-out test leaves no process behind, and a red CI run is named at session start and on the project line"
status: merged
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
commit: "project-os 7aafe6c, 857f1be, c5f0da7, 22ed25e, 6f31c4f, e001738; project-os-cockpit 80955d1, 98ffb90, d7033c8, 31b9615"
pr: ""
impacts: ["tools/scripts/run-tests.py", "tools/scripts/test-status.py", "tools/scripts/ci-status.py", "tools/scripts/gradle-test-progress.gradle", "tools/scripts/hooks/pre-push", "tools/instructions/TEST-RUNS.md", "tools/instructions/LIFECYCLE.md", "tools/instructions/HOOKS.md", "tools/skills/test-authoring/SKILL.md", "tools/adapters/claude-code/hooks/snapshot-freshness.sh", "tools/adapters/codex/hooks/dispatch.py", "tools/adapters/claude-code/plugin/hooks/register.ts", "tools/adapters/claude-code/ADAPTER.md", ".github/workflows/validate-docs.yml", "tools/scripts/validate-docs.py", ".project-os/"]
platforms: []
issues: []
features: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
reviewed_by: ""
review_date: ""
review_verdict: ""
related: ["[[REQ-0038-A-Test-Run-Can-Be-Watched-From-Outside-The-Runner]]", "[[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]", "[[RISK-0007-Session-Start-And-The-Status-Line-Depend-On-GitHub-And-Gh]]", "[[RISK-0008-Killing-A-Timed-Out-Commands-Process-Group-Can-Reach-Further-Than-The-Test]]", "[[project-os-cockpit#FEAT-0161]]"]
---

# A test run can be watched, and a red CI run is named

## Summary

After its next template sync, a project-os repo shows how far its tests have got while they run, and names a failed CI run without anyone asking. `run-tests.py` writes `.project-os/runs/latest.json` as it goes, with one log per command. `test-status.py` draws it in a second terminal, and its one-line segment ends the project line above the Claude Code prompt, for example `tests 44/139 ✗1 ⏱2 ▶ TST-0270 8m · CI ✗ android-tests 8bf1562`. Session start ends with one line per workflow whose latest run on the branch failed or is running. A test that runs out of time now takes every process it started with it.

What changed for someone using a synced repo:

- **During a push**, `python3 tools/scripts/test-status.py` in another terminal shows one block per test command and lists the failing, timed-out and running ones as they happen. The pre-push hook's own lines arrive as they are printed, no longer in 8 KB steps.
- **A timed-out command** has its whole process group stopped, TERM then KILL. Before, `./gradlew` and its test worker could run on for hours. Ctrl-C on the runner stops the running command the same way.
- **After a push**, the hook says to run `python3 tools/scripts/ci-status.py --wait`, which waits for CI's runs on that commit, names the failing tests, and exits 1 on a failure. LIFECYCLE.md close-out step 9 says the same.
- **At session start** and on the project line, a red workflow stays shown until a later run of it is green. No issue note is created for it.
- **A long command can report finer progress** by appending lines to the file `PROJECT_OS_TEST_PROGRESS` names. `tools/scripts/gradle-test-progress.gradle` does it for Gradle with `--init-script`; the test-authoring skill sketches the same for xcodebuild.
- **The cockpit's Tests page**, in the desktop app, shows the same blocks filling in live, a link from each to its log, and the latest CI runs (project-os-cockpit FEAT-0161). The template's `tools/cockpit/` copy carries it from project-os e001738.

## Impact

- No screen changed: the change is to the template's scripts, hooks and plugin. The cockpit's Tests page is recorded in project-os-cockpit's own change note, CHG-20261022-The-Tests-Page-Shows-The-Live-Test-Run-And-The-Latest-CI-Run.

## What a project does by hand

- **Its own test workflows upload the run file.** The template's `validate-docs.yml` does it already. A workflow such as your-trainer's `android-tests.yml` adds the step in `tools/instructions/TEST-RUNS.md`, "Uploading the run file from a workflow", after its test step. Until it does, `ci-status.py` names the failed job instead of the failing tests, and a workflow that runs plain `./gradlew test` instead of `run-tests.py` writes no run file at all.
- **A repo that keeps its own `validate-docs.yml`** (`keep_local` in `.project-os-sync`, as here) adds the same step by hand. This repo's was added with the sync of e001738.
- **`CLAUDE.md` lists the new instruction file.** The validator's INDEX-COVERAGE warning names it until the line `- Test runs and CI results you can watch: tools/instructions/TEST-RUNS.md` is added under "Reference instructions".
- **A person who wants the segment on their own status line** adds the command in ADAPTER.md, "Tests and CI on the status line". The template never writes `statusLine`.
- **A Gradle test note that wants finer progress** adds `--init-script tools/scripts/gradle-test-progress.gradle` to its `command:`. Nothing changes until it does.

## Documentation Coverage (All Types Considered)

- features: new (FEAT-0042)
- requirements: new (REQ-0038, REQ-0039)
- tasks: new (TASK-0211 to TASK-0216)
- issues: not-applicable
- tests: new (TST-0048 to TST-0051)
- workflows: not-applicable
- decisions: not-applicable; ADR-0025 holds, because the run file is runtime state in the gitignored `.project-os/` and the runner still never writes to a note
- risks: new (RISK-0007, RISK-0008)
- changes: new (this note)
- snapshot: updated

## Follow-ups

- [x] Release the cockpit into the template's `tools/cockpit/`: project-os e001738, on Edwin's word on 2026-10-22. It also carries FEAT-0157 and FEAT-0159, whose walks are still owed. The template was pushed, its CI is green, and every repo under ~/Dev/repos took the sync that day; their CLAUDE.md files list TEST-RUNS.md.
- [ ] `npm run build` in project-os-cockpit's `desktop/` at the next restart of the desktop app; until then the cockpit's stale-build test fails.
- [ ] Walk TST-0051 on a scratch branch.
- [ ] Run your-trainer's `android-tests.yml` and `ios-tests.yml` tests through `run-tests.py`, then add the upload step. They call `./gradlew` and `xcodebuild` directly, so today there is no run file to upload. Their latest runs, and link-check's, have been red on cc90d5a since 2026-10-17 and 2026-10-19.
