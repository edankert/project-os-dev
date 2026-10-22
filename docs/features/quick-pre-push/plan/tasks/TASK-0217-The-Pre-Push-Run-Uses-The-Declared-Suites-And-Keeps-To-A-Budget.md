---
type: "[[task]]"
id: TASK-0217
aliases: ["TASK-0217"]
title: "The pre-push run uses the suites the repo declares, and stops at a time budget without refusing the push"
status: doing
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"]
parent: "[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"
effort: "M"
due: ""
depends: []
blocks: []
related: ["[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]", "[[RISK-0009-A-Quicker-Pre-Push-Lets-More-Failures-Reach-CI]]"]
tests: ["[[TST-0052-The-Pre-Push-Run-Keeps-To-Its-Budget-And-Blocks-Only-On-A-Real-Failure]]"]
---

# The pre-push run uses the declared suites, and stops at a budget without refusing the push

your-trainer's pre-push ran 132 commands for 2.5 hours. A repo can now declare a few suite commands for the pre-push run, and the run ends at a time budget.

## Definition of Done
- [ ] `run-tests.py --pre-push` sets the source to `pre-push`, reads `prepush.suite_commands` (a YAML list) from SNAPSHOT.yaml and runs each once, each as one entry with `tests: []` and `label: "suite N"`. Without the list it runs every note's command.
- [ ] The budget is `PROJECT_OS_PREPUSH_BUDGET` (minutes), else `prepush.budget_minutes`, else 15. A command's timeout is the smaller of `--timeout` and what is left of the budget. When the budget runs out, the running command is `timed_out` and the rest are `skipped` with "the pre-push budget of N min ran out".
- [ ] A `skipped` command does not count as failing. The printed summary counts it, and the exit code is 0 unless a command failed.
- [ ] TEST-RUNS.md lists `skipped` and `label`; `test-status.py` draws `skipped` as `–`, lists it with its reason, and labels an entry with no tests by its `label`.
- [ ] `hooks/pre-push` calls `run-tests.py --pre-push` and says that CI checks what it skipped.
- [ ] Without `--pre-push`, `prepush:` is not read.

## Steps
- [ ] Runner
- [ ] Hook, viewer, docs
- [ ] Tests in `test-prepush.sh`
