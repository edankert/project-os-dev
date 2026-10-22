---
type: "[[test]]"
id: TST-0051
aliases: ["TST-0051"]
title: "During a push, a second terminal, the project line and the cockpit's Tests page show the run filling in, and a red CI run is named at the next session start"
status: active
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
scope: feature
level: acceptance
entrypoint: "A project-os repo that has taken the template sync, with a GitHub remote and gh logged in"
command: ""
last_verified: ""
covers: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
issues: []
tasks: ["[[TASK-0213-A-Terminal-View-And-A-Status-Line-Segment-Read-The-Progress-File]]", "[[TASK-0214-CI-Results-Are-Fetched-And-Named-At-Session-Start-And-After-A-Push]]", "[[TASK-0215-The-Project-Line-Shows-The-Tests-And-CI-Segment]]", "[[TASK-0216-The-Cockpits-Tests-Page-Shows-The-Live-Run-And-The-Latest-CI-Run]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[TST-0048-The-Runner-Writes-A-Progress-File-And-Leaves-No-Process-Behind]]", "[[TST-0049-The-Terminal-View-And-The-Segment-Read-The-Progress-File]]", "[[TST-0050-The-CI-Status-Script-Names-A-Failed-Run-And-Fails-Nothing-Without-Gh]]"]
area: "Test runs and CI"
after: []
---

# A push shows its test progress, and a red CI run is named at session start

## Setup

A synced project-os repo with at least three test notes that carry a `command:`, the pre-push hook installed (`bash tools/scripts/install-git-hooks.sh`), a GitHub remote, and `gh auth status` logged in. The cheapest way to get a failing test is a scratch branch with one test note whose command is `false`; the cheapest slow one is `sleep 30`. The cockpit is open on the repo, and Claude Code is open in a second terminal.

## Steps

1. On the scratch branch, run `git push -u origin HEAD`.
2. While the hook runs, in another terminal, run `python3 tools/scripts/test-status.py`.
3. Look at the project line above the Claude Code prompt.
4. Open the cockpit's Tests page.
5. Click the failing command's block.
6. When the hook has refused the push, push again with `--no-verify`, then run `python3 tools/scripts/ci-status.py --wait`.
7. When CI has failed, start a new Claude Code session in the repo.

## Expect

- Step 2: the header names the repo, `pre-push`, the time so far and how many commands have finished; the blocks fill in as commands finish; the failing command is listed under the blocks with its test ID as soon as it fails, while later commands still run.
- Step 3: the line ends with `tests` and the counts, such as `tests 2/4 ✗1 ▶ TST-0003`, while the hook runs.
- Step 4: the same blocks, filling in without a reload.
- Step 5: the command's whole output opens.
- Step 6: the script says it is waiting for the run on the pushed commit, then reports it failed, names the failing test ID and the run's link, and exits 1.
- Step 7: the orientation ends with one line naming the workflow, the commit, how long ago, the failing test ID and the run's link; the project line shows `CI ✗`.

## Not this check

- That the progress file's format is right, and that a timed-out command leaves no process: TST-0048 checks both by command.
- The segment's exact text in each state: TST-0049.
- What happens without `gh` or a network: TST-0050.
