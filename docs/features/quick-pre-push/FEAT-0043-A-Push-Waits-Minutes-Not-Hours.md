---
type: "[[feature]]"
id: FEAT-0043
aliases: ["FEAT-0043"]
title: "A push waits minutes for its tests, not hours, and only a real failure in the pushed code stops it"
status: doing
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["Edwin, 2026-10-22, after your-trainer's push was refused at 2.5 hours: 'We cannot be held hostage to the testing frameworks and the tests, can you fix this?'", "Edwin, 2026-10-22: 'Can you build the suggested implementation to make sure pushing doesn't take this long in the future?'"]
goal: "In every project-os repo, the pre-push hook finishes within a time budget the repo sets, 15 minutes by default; it runs the suites the repo declares instead of every note's command; and it refuses a push only when a test that needs nothing outside the commit fails. CI on GitHub stays the full verdict."
requirements: []
tasks: ["[[TASK-0217]]", "[[TASK-0218]]", "[[TASK-0219]]"]
release: ""
acceptance_exception: ""
acceptance: "[[TST-0052-The-Pre-Push-Run-Keeps-To-Its-Budget-And-Blocks-Only-On-A-Real-Failure]]"
design: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related:
  - "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
  - "[[ADR-0025]]"
  - "[[RISK-0009-A-Quicker-Pre-Push-Lets-More-Failures-Reach-CI]]"
---

# A push waits minutes for its tests, not hours, and only a real failure in the pushed code stops it

## Goal

A push in a project-os repo spends at most a set time in the pre-push hook, 15 minutes unless the repo says otherwise. A repo can declare the few suite commands its pre-push should run, and the hook then runs those instead of every note's own command. A test that checks something outside the commit, such as a live website, does not run before a push. A test that fails because the machine's tools are broken, such as a simulator that crashed before the test connected, counts as unrunnable and does not stop the push. CI still runs everything and is still the verdict.

## Why

your-trainer, 2026-10-22:

- The pre-push hook ran 132 commands one after another and took about 2.5 hours. 61 of the commands run a full iOS `xcodebuild test`.
- All 8 commands that hit the 10-minute timeout run `xcodebuild`, and each waited on an iPad simulator in a bad state.
- TST-0022 counted as failing because the simulator killed the app "before establishing connection". The code was fine.
- TST-0362 counted as failing because it reads the live website, which had not been published yet. None of the 179 commits touched it.
- The push went with `--no-verify`. your-trainer's CLAUDE.md says the pre-push hook "runs unit tests automatically", which was the hook's job before the template's hook replaced it.

## Scope

All of it in the template, `~/Dev/repos/project-os`:

1. `run-tests.py --pre-push` runs the commands in `prepush.suite_commands` from `SNAPSHOT.yaml`, once each, when the repo declares them. Without them it runs every note's command, as today.
2. A time budget for the whole pre-push run: `prepush.budget_minutes`, 15 by default, or `PROJECT_OS_PREPUSH_BUDGET`. When it runs out, the running command is stopped, the commands left are marked `skipped`, and the push goes ahead.
3. A test note may say what it needs: `needs: [network]`, and other values from TAXONOMY.md. The pre-push run skips notes whose needs appear in `prepush.skip_needs`, which is `[network]` by default.
4. Exit code 75 (`EX_TEMPFAIL`) from a command means the environment was not usable. The runner counts it as unrunnable in every mode. `env-guard.py` wraps a command and turns known tool failures into 75, with presets for `xcodebuild` and for an Android device or emulator.
5. The new command state `skipped` in the progress file, shown by `test-status.py`, with the reason.
6. The pre-push hook calls `run-tests.py --pre-push` and says what the run skipped and that CI checks it.

Out of scope: any change in CI's behaviour. `run-tests.py` without `--pre-push` ignores `prepush:` and `needs:`, so CI and a run by hand still run every command, and an unrunnable test still fails CI unless `PROJECT_OS_ALLOW_UNRUNNABLE=1`. The cockpit's Tests page shows `skipped` as its own word, which it already does for a state it does not know; giving it a symbol of its own is a cockpit change for later.

## Acceptance

1. With `prepush.suite_commands` declared, `run-tests.py --pre-push` runs each listed command once and no note's own command. Without it, the run is every note's command, as before.
2. With a budget of N minutes, the run stops within N minutes plus the kill grace period. The command that was running is `timed_out`, every later one is `skipped` with the reason "the pre-push budget of N min ran out", and the exit code is 0 unless an earlier command failed.
3. A note with `needs: [network]` is `skipped` in a pre-push run, with the reason "needs network", and runs in a run without `--pre-push`.
4. A command that exits 75 is `unrunnable` with the reason "the environment was not usable", locally and in CI.
5. `env-guard.py --preset xcodebuild -- CMD` exits 75 when CMD fails and its output contains "before establishing connection", passes CMD's exit code through for any other failure, and passes its output through as it arrives.
6. `validate-docs.sh` reports a `needs:` value TAXONOMY.md does not list.
7. `test-status.py` shows a `skipped` command with its own symbol and its reason, and does not count it as failing.

## Verification

On 2026-10-22, in the template (project-os ad7b307):

- `test-prepush.sh`: 45 assertions, 0 failed (TST-0052, also run through `run-tests.py --filter TST-0052` here).
- Every `tools/scripts/test-*.sh` and `test-*.py` passes; `generate-adapters.py --check`: 68 current; `validate-docs.sh`: OK.
- Synced into this repo and into your-trainer on 2026-10-22. Not yet: the independent review.

## Links

- Plan: `plan/PLAN.md`
- Requirement: [[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]
- Risk: [[RISK-0009-A-Quicker-Pre-Push-Lets-More-Failures-Reach-CI]]
- Acceptance: [[TST-0052-The-Pre-Push-Run-Keeps-To-Its-Budget-And-Blocks-Only-On-A-Real-Failure]]
