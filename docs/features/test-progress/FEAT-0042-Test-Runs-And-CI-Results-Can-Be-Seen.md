---
type: "[[feature]]"
id: FEAT-0042
aliases: ["FEAT-0042"]
title: "A test run shows how far it has got while it runs, and a failed CI run is named without anyone asking"
status: doing
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["Edwin, 2026-10-22, after your-trainer's pushes of 2026-10-21 and 2026-10-22: 'Plan and build, in one go, a way to see test progress while tests run, and to see CI failures, for every project-os project'", "Edwin, 2026-10-22, decided: build it in one go; no ISS note is created when CI fails; it lives in the template and reaches projects through the sync"]
goal: "In every project-os repo, a person or agent can see how far a test run has got while it runs, from a second terminal, the Claude Code status line or the cockpit's Tests page; a timed-out test leaves no process behind; and a failed CI run on the branch is named at session start and on the status line until a later run is green."
requirements: []
tasks: ["[[TASK-0211]]", "[[TASK-0212]]", "[[TASK-0213]]", "[[TASK-0214]]", "[[TASK-0215]]", "[[TASK-0216]]", "[[TASK-0224]]", "[[TASK-0221]]"]
release: ""
acceptance_exception: ""
acceptance: "[[TST-0051-A-Push-Shows-Its-Test-Progress-And-A-Red-CI-Run-Is-Named-At-Session-Start]]"
design: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related:
  - "[[ADR-0025]]"
  - "[[RISK-0007-Session-Start-And-The-Status-Line-Depend-On-GitHub-And-Gh]]"
  - "[[RISK-0008-Killing-A-Timed-Out-Commands-Process-Group-Can-Reach-Further-Than-The-Test]]"
  - "[[FEAT-0041-Project-Os-Mod]]"
---

# A test run shows how far it has got, and a failed CI run is named without asking

## Goal

A push that runs the tests in the pre-push hook can be watched from a second terminal, the Claude Code status line, or the cockpit's Tests page, and each shows which tests have failed so far. A test that runs out of time no longer leaves Gradle or any other child process running. After a push, a failed CI run on the branch is named at the next session start and on the status line, with its failing test IDs, until a later run is green.

## Why

On 2026-10-21 and 2026-10-22 in your-trainer:

- A push sat in the pre-push hook for hours. `run-tests.py` ran 139 commands one after another, and its log only grew in 8 KB steps, because Python buffers stdout when it goes to a file. TST-0022 failed in the first few minutes, and nobody knew for over an hour.
- Two Gradle processes from an earlier push ran for 18 hours. On a timeout, `run_one()` killed only the shell that `shell=True` starts, so `./gradlew` and its test worker carried on.
- Nothing told the user when CI failed after a push. LIFECYCLE.md step 9 says to check `gh run list --limit 1`, and nothing shows the answer if the agent forgets or the session ended.

## Scope

In scope, all in the template (`~/Dev/repos/project-os`), and in project-os-cockpit for the Tests page:

1. `run-tests.py` writes a progress file, `.project-os/runs/latest.json`, each time a command starts or finishes, and one log per command beside it. The format is versioned and written down once, in `tools/instructions/TEST-RUNS.md`.
2. A command may report finer progress by appending lines to the file `PROJECT_OS_TEST_PROGRESS` names. The test-authoring skill documents the line format, with a Gradle example and a note on xcodebuild.
3. `test-status.py` draws the run in a terminal (`--watch`, `--once`) and prints one short status-line segment (`--segment`).
4. The project-os mod's line above the prompt shows the same segment, so every synced repo has it with nothing configured. A user's own `statusLine` may call `test-status.py --segment` as well; the sync never writes `statusLine`.
5. The cockpit's Tests page shows the run's grid, filled in live, a link from each block to its log, and the latest CI run.
6. `ci-status.py` fetches the latest run of each workflow on the branch with `gh`, saves it to `.project-os/ci/latest.json`, and names failing tests from the progress file that the template's workflow uploads as an artifact.
7. Session start prints one line per workflow whose latest run failed or is running. The pre-push hook tells the agent to run `ci-status.py --wait`, and LIFECYCLE.md step 9 points at it.
8. Each command runs in its own process group, and a timed-out command's whole group is killed. The runner's own lines are written as soon as they are printed.

Out of scope: changing any project's own tests or workflows; creating an `ISS-*` when CI fails (Edwin, 2026-10-22); the runner writing to a note (ADR-0025).

## Acceptance

1. While `run-tests.py` runs, `.project-os/runs/latest.json` names every command with its test IDs and its state (waiting, running, passing, failing, unrunnable or timed out), and is rewritten when each command starts and finishes. The file is never seen half-written. Each command's whole output is in its own log file.
2. A command that appends `{"done": 12, "total": 60, "now": "X"}` to `$PROJECT_OS_TEST_PROGRESS` has that line in its entry while it runs; a command that ignores the variable still runs and shows as one block.
3. `test-status.py --once`, run in a second terminal during a run, prints the header, one block per command, and the failing, timed-out and running commands underneath. It reads only the progress file.
4. `test-status.py --segment` prints `tests 44/139 ✗1 ⏱2 ▶ TST-0270 8m` during a run and `CI ✗ android-tests 8bf1562` when CI's latest run failed, and prints nothing when there is nothing to show. The project-os mod's line shows the same text.
5. A command that starts a child and sleeps past its timeout leaves no process behind once the runner reports it timed out.
6. The runner's lines reach a file as they are printed, not in 8 KB steps.
7. `ci-status.py` saves the latest run of each workflow on the branch, names the failing test IDs of a run that uploaded its progress file, and with no `gh`, no network or no login says so and exits 0.
8. The session-start orientation adds one line for each workflow whose latest run failed or is still running, naming the workflow, the commit, how long ago, the failing test IDs and the run's URL. It reuses a result younger than five minutes and never waits more than a few seconds on the network.
9. The cockpit's Tests page shows the grid, fills it in as the progress file changes, links each block to its log, and shows the latest CI run.

## Verification

On 2026-10-22, in the template:

- `for t in tools/scripts/test-*.sh; do bash "$t"; done`: all 38 scripts pass, among them the three new ones: `test-run-progress.sh` (32 assertions, TST-0048), `test-test-status.sh` (22, TST-0049) and `test-ci-status.sh` (28, TST-0050). The three Python test scripts pass.
- `claude plugin test tools/adapters/claude-code/plugin`: 28 pass on Claude Code 2.1.308.
- `generate-adapters.py --check`: 68 artifacts current. `validate-docs.sh`: OK.
- In project-os-cockpit: `tests/test_test_runs.py`, 27 pass; the full suite 2281 passed, 11 skipped, 1 failed (`test_desktop_build_is_not_stale`, which waits for `npm run build` at the desktop app's next restart).
- Live: `ci-status.py` against GitHub for project-os and your-trainer; the Gradle init script on a three-test project through `run-tests.py`.

Released: the cockpit's Tests page reached the template's `tools/cockpit/` in project-os e001738, and every repo under ~/Dev/repos synced it on 2026-10-22. Not yet: the TST-0051 walk and the independent review.

## Links

- Plan: `plan/PLAN.md`
- Requirements: [[REQ-0038-A-Test-Run-Can-Be-Watched-From-Outside-The-Runner]], [[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]
- Risks: [[RISK-0007-Session-Start-And-The-Status-Line-Depend-On-GitHub-And-Gh]], [[RISK-0008-Killing-A-Timed-Out-Commands-Process-Group-Can-Reach-Further-Than-The-Test]]
- Acceptance: [[TST-0051-A-Push-Shows-Its-Test-Progress-And-A-Red-CI-Run-Is-Named-At-Session-Start]]
