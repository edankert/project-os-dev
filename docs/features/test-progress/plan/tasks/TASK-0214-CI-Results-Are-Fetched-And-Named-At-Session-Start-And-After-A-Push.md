---
type: "[[task]]"
id: TASK-0214
aliases: ["TASK-0214"]
title: "ci-status.py fetches each workflow's latest run on the branch, the template's workflow uploads the progress file, session start names a failed run, and the pre-push hook points at ci-status.py --wait"
status: done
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
- [x] `ci-status.py` runs `gh run list` for the current branch, keeps the newest run and the newest finished run of each workflow, and saves them to `.project-os/ci/latest.json` (format in TEST-RUNS.md).
- [x] For a failed run it downloads the `project-os-test-run` artifact with `gh run download` and names the failing test IDs; without the artifact it names the failing jobs from `gh run view --json jobs`. A finished run's details are fetched once.
- [x] `--max-age SECONDS` reuses a younger result; `--session-line` prints one line per workflow whose latest run failed or is running, within a budget of a few seconds; `--wait` polls the runs for HEAD until they end, reports, and exits 1 on a failure.
- [x] No `gh`, no network, no login, or an `origin` not on GitHub: it says so (silently at session start) and exits 0. `PROJECT_OS_CI_STATUS=0` turns it off.
- [x] `validate-docs.yml` uploads `.project-os/runs/` as `project-os-test-run`, always, with hidden files included. TEST-RUNS.md says how a project's own workflow adds the same step.
- [x] `snapshot-freshness.sh` and the Codex `dispatch.py` print the session line after the orientation; HOOKS.md HC-002 says so.
- [x] The pre-push hook passes `--source pre-push` and, when the tests pass, prints the `ci-status.py --wait` follow-up. LIFECYCLE.md step 9 points at it, within the word budget.
- [x] `test-ci-status.sh` covers each of these with a fake `gh` on PATH.

## Steps
- [x] ci-status.py
- [x] Workflow upload
- [x] Session line in both adapters
- [x] Pre-push follow-up and LIFECYCLE.md
- [x] Test script

## Notes

Built in project-os 857f1be.

- `test-ci-status.sh` (TST-0050), 28 assertions passing against a fake `gh` that answers from fixture files and logs every call. Two changed copies each fail one assertion: ignoring the session budget fails the slow-GitHub case (10 s instead of at most 4), and re-downloading a finished run's artifact fails "does not download the same run again".
- Run live on 2026-10-22: in project-os, two green workflows in 2.2 s. In your-trainer, Android Tests, iOS Tests and link-check have all been red on cc90d5a for three to five days, each named by its failed job (those workflows upload no run file yet).
- The no-`gh` case uses a PATH holding only `python3` and `git`, because a GitHub runner has a real `gh` in `/usr/bin`.
- `snapshot-freshness.sh` prints the CI lines after the slice or the reminder. `test-ci-status.sh` runs the real hook on a fixture repo and finds the line last. The Codex `dispatch.py` appends them to the SessionStart context; `test-codex-adapter.sh` passes.
- LIFECYCLE.md is 997 words after the step 9 change; `test-word-budgets.sh` passes, with the Cursor copy regenerated.
- project-os-dev keeps its own `validate-docs.yml` (`keep_local` in `.project-os-sync`), so the upload step did not reach it through the sync.
