---
type: "[[task]]"
id: TASK-0214
aliases: ["TASK-0214"]
title: "ci-status.py fetches each workflow's latest run on the branch, the template's workflow uploads the progress file, session start names a failed run, and the pre-push hook points at ci-status.py --wait"
status: backlog
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
parent: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
effort: "M"
due: ""
depends: ["[[TASK-0211-The-Runner-Writes-A-Progress-File-And-One-Log-Per-Command]]"]
blocks: []
related: ["[[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]", "[[RISK-0007-Session-Start-And-The-Status-Line-Depend-On-GitHub-And-Gh]]"]
tests: ["[[TST-0050-The-CI-Status-Script-Names-A-Failed-Run-And-Fails-Nothing-Without-Gh]]"]
---

# Ci-status.py fetches each workflow's latest run on the branch, the template's workflow uploads the progress file, session start names a failed run, and the pre-push hook points at ci-status.py --wait

After a push, nothing showed CI's result unless the agent remembered `gh run list`. After this task the next session start names a failed run, and the pre-push hook tells the agent how to wait for it.

## Definition of Done
- [ ] `ci-status.py` runs `gh run list` for the current branch, keeps the newest run and the newest finished run of each workflow, and saves them to `.project-os/ci/latest.json` (format in TEST-RUNS.md).
- [ ] For a failed run it downloads the `project-os-test-run` artifact with `gh run download` and names the failing test IDs; without the artifact it names the failing jobs from `gh run view --json jobs`. A finished run's details are fetched once.
- [ ] `--max-age SECONDS` reuses a younger result; `--session-line` prints one line per workflow whose latest run failed or is running, within a budget of a few seconds; `--wait` polls the runs for HEAD until they end, reports, and exits 1 on a failure.
- [ ] No `gh`, no network, no login, or an `origin` not on GitHub: it says so (silently at session start) and exits 0. `PROJECT_OS_CI_STATUS=0` turns it off.
- [ ] `validate-docs.yml` uploads `.project-os/runs/` as `project-os-test-run`, always, with hidden files included. TEST-RUNS.md says how a project's own workflow adds the same step.
- [ ] `snapshot-freshness.sh` and the Codex `dispatch.py` print the session line after the orientation; HOOKS.md HC-002 says so.
- [ ] The pre-push hook passes `--source pre-push` and, when the tests pass, prints the `ci-status.py --wait` follow-up. LIFECYCLE.md step 9 points at it, within the word budget.
- [ ] `test-ci-status.sh` covers each of these with a fake `gh` on PATH.

## Steps
- [ ] ci-status.py
- [ ] Workflow upload
- [ ] Session line in both adapters
- [ ] Pre-push follow-up and LIFECYCLE.md
- [ ] Test script

## Notes

Filled in as the work lands.
