---
type: "[[test]]"
id: TST-0053
aliases: ["TST-0053"]
title: "A push gets a docs verdict and a tests verdict, a flaky test is named, and a commit that fails the docs checks is refused before it leaves"
status: active
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
scope: feature
level: acceptance
entrypoint: "A project-os repo with a GitHub remote, after the template sync that carries FEAT-0044, with gh logged in"
command: ""
last_verified: ""
covers: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
issues: []
tasks: ["[[TASK-0225]]", "[[TASK-0226]]", "[[TASK-0227]]", "[[TASK-0228]]", "[[TASK-0229]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[TST-0051-A-Push-Shows-Its-Test-Progress-And-A-Red-CI-Run-Is-Named-At-Session-Start]]", "[[TST-0052-The-Pre-Push-Run-Keeps-To-Its-Budget-And-Blocks-Only-On-A-Real-Failure]]"]
area: "Test runs and CI"
after: []
---

# A push gets a docs verdict and a tests verdict, and a flaky test is named

## Setup

A synced project-os repo with a GitHub remote, the hooks installed (`bash tools/scripts/install-git-hooks.sh`), and `gh auth status` logged in. Work on a scratch branch. The cheapest flaky test is a test note whose command fails when a marker file is missing and creates it: `test -f /tmp/flaky-marker || { touch /tmp/flaky-marker; false; }`. On GitHub's runner the file does not exist at the start of the job, so the first run fails and the second passes.

## Steps

1. Change a task note's `status:`, run `python3 tools/scripts/sync-snapshot.py`, then commit only the note, leaving `SNAPSHOT.yaml` unstaged. Run `git push -u origin HEAD`.
2. Stage `SNAPSHOT.yaml`, amend the commit, add the flaky test note above in the same commit, and push again.
3. Open the validate-docs run for that push on GitHub.
4. Change the flaky note's command to `false`, commit and push with `--no-verify`. Run `python3 tools/scripts/ci-status.py --wait`.
5. On the template repo, open the latest run of the link-check workflow, or start one with `gh workflow run link-check.yml`.

## Expect

- Step 1: the pre-push hook prints the validator's finding about `SNAPSHOT.yaml`, says the commit fails checks the working tree passes, runs no tests, and refuses the push.
- Step 2: the hook runs the tests and the push goes through.
- Step 3: the run shows two jobs, "docs" and "tests", both green. The summary page shows a warning naming the flaky test note. The end of the tests job's log names it as flaky.
- Step 4: the run shows "docs" green and "tests" red. `ci-status.py` names the failing test note.
- Step 5: the run is green, or red only for a link outside `docs/reference/` and `docs/archive/` that answers with an error other than 403, 405, 406 or 429.

## Not this check

- That `PROJECT_OS_CI_RETRIES=0` turns the retry off, and that a run without `CI` does not retry: the test script TASK-0227 adds checks both by command.
- That the pre-push run keeps to its budget and skips network checks: TST-0052.
- That a red run is named at session start: TST-0051.
