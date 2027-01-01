---
type: "[[plan]]"
title: "Delivery plan: test runs that can be watched, and CI results that reach the user"
status: active
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]", "Chat, 2026-10-22, on planning and building in one session"]
implements: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
related: ["[[REQ-0038-A-Test-Run-Can-Be-Watched-From-Outside-The-Runner]]", "[[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]", "[[RISK-0007-Session-Start-And-The-Status-Line-Depend-On-GitHub-And-Gh]]", "[[RISK-0008-Killing-A-Timed-Out-Commands-Process-Group-Can-Reach-Further-Than-The-Test]]", "[[ADR-0025]]"]
---

<!-- Plans deliberately carry no `id:` / `aliases:`; see docs/__templates__/plan.md. -->
# Delivery plan: test runs that can be watched, and CI results that reach the user

After this plan, every synced project-os repo writes a progress file while its tests run, and three viewers read it: a terminal view, a status-line segment, and the cockpit's Tests page. A script fetches CI's latest runs, and session start names a failed one. All code lands in the template, `~/Dev/repos/project-os`, except the Tests page, which is built in project-os-cockpit and released into the template's `tools/cockpit/`. Decided 2026-10-22: all of it is done in one session, so the six tasks are built in order without stopping between them.

## Where the code goes

All paths are in the template unless named otherwise.

- `tools/instructions/TEST-RUNS.md` (new): the two file formats, version 1. This is the only place they are defined; everything else points here.
- `tools/scripts/run-tests.py`: the progress file, the per-command logs, `PROJECT_OS_TEST_PROGRESS`, process groups and line-buffered output.
- `tools/scripts/test-status.py` (new): the terminal view and the segment.
- `tools/scripts/ci-status.py` (new): the `gh` fetch, the cache, `--wait`, and the session line.
- `tools/scripts/hooks/pre-push`: passes `--source pre-push` and prints the `ci-status.py --wait` follow-up.
- `tools/adapters/claude-code/hooks/snapshot-freshness.sh` and `tools/adapters/codex/hooks/dispatch.py`: the CI line at session start.
- `tools/adapters/claude-code/plugin/hooks/register.ts`: the segment on the project line.
- `.github/workflows/validate-docs.yml`: uploads `.project-os/runs/` as the `project-os-test-run` artifact.
- `tools/skills/test-authoring/SKILL.md`, `tools/instructions/HOOKS.md`, `tools/instructions/LIFECYCLE.md` step 9, `tools/adapters/claude-code/ADAPTER.md`.
- project-os-cockpit `src/project_os_cockpit/`: the Tests page, then `tools/scripts/release-to-project-os.sh`.

## Delivery sequence

1. [[TASK-0211-The-Runner-Writes-A-Progress-File-And-One-Log-Per-Command|TASK-0211]]: the format, the progress file, the logs, and the progress lines.
2. [[TASK-0212-A-Timed-Out-Command-Leaves-No-Process-And-The-Runners-Lines-Arrive-As-Printed|TASK-0212]]: the two runner fixes, each with a test that fails without it.
3. [[TASK-0213-A-Terminal-View-And-A-Status-Line-Segment-Read-The-Progress-File|TASK-0213]]: `test-status.py`.
4. [[TASK-0214-CI-Results-Are-Fetched-And-Named-At-Session-Start-And-After-A-Push|TASK-0214]]: `ci-status.py`, the artifact upload, the session line, the pre-push follow-up and LIFECYCLE.md step 9.
5. [[TASK-0215-The-Project-Line-Shows-The-Tests-And-CI-Segment|TASK-0215]]: the mod's line.
6. [[TASK-0216-The-Cockpits-Tests-Page-Shows-The-Live-Run-And-The-Latest-CI-Run|TASK-0216]]: the Tests page, in project-os-cockpit, released into the template.

Then the change note, the template synced into this repo, and the independent review.

## Decisions taken while planning

- **The status-line part is a segment, not a `statusLine` setting.** A project-level `statusLine` replaces the user's own, and wrapping it means the sync writes into a setting the user owns. Instead, `test-status.py --segment` prints the text, the project-os mod puts it on the line it already draws above the prompt (so a synced repo shows it with nothing configured), and a user who has a status line adds one call to it. ADAPTER.md says how.
- **`.project-os/` ignores itself.** `.gitignore` is project-owned and the sync never touches it, so the first script to create `.project-os/` writes `.project-os/.gitignore` containing `*`. Nothing in the directory is ever committed, and the mod's write check (`fingerprint.sh`, which uses `--exclude-standard`) does not count it as a write.
- **A timed-out command still counts as unrunnable** for the runner's exit code and printed summary, as today. Only the progress file gives it its own state, `timed_out`.
- **The process group is killed only on a timeout or when the runner itself is stopped**, never after a command exits normally, so a Gradle daemon a passing command left running stays warm.
- **The session-start fetch has a budget of a few seconds**, and the status line and segment never touch the network. The mod's background refresh calls `ci-status.py --max-age 300` between turns.

## Risk scan

- New artifact paths, `.project-os/runs/` and `.project-os/ci/`: gitignored by their own `.gitignore`; no risk note beyond this line.
- A network call at session start, and a status-line segment: [[RISK-0007-Session-Start-And-The-Status-Line-Depend-On-GitHub-And-Gh|RISK-0007]].
- Killing a whole process group: [[RISK-0008-Killing-A-Timed-Out-Commands-Process-Group-Can-Reach-Further-Than-The-Test|RISK-0008]].
- New environment variable `PROJECT_OS_TEST_PROGRESS`, set by the runner for its children: a contract, written in TEST-RUNS.md; no new required configuration.
- New external dependency: `gh` is optional, already used by LIFECYCLE.md step 9; `actions/upload-artifact@v4` in the template workflow.

## Impact analysis

REQ-0038 and REQ-0039 were checked against ADR-0025 (the runner never writes to a note) and REQ-0003/REQ-0004 (hook contracts). The progress file lives only in the gitignored `.project-os/`, holds no verdict a note reads, and is runtime state, so ADR-0025 holds. HC-002 (startup orientation) gains one optional line and keeps failing open. No conflict.
