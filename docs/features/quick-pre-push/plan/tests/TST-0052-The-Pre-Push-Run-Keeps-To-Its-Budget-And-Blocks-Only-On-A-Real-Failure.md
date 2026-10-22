---
type: "[[test]]"
id: TST-0052
aliases: ["TST-0052"]
title: "The pre-push run uses the declared suites, keeps to its budget, skips network checks, and counts exit 75 as unrunnable"
status: active
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"]
scope: feature
level: integration
entrypoint: "../project-os/tools/scripts/test-prepush.sh"
command: "bash ../project-os/tools/scripts/test-prepush.sh"
covers: ["[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]"]
issues: []
tasks: ["[[TASK-0217-The-Pre-Push-Run-Uses-The-Declared-Suites-And-Keeps-To-A-Budget]]", "[[TASK-0218-A-Test-Note-Says-What-It-Needs-And-The-Pre-Push-Run-Skips-Network-Checks]]", "[[TASK-0219-A-Broken-Environment-Exits-75-And-Counts-As-Unrunnable]]"]
artifacts: []
adequacy: "45 assertions passing 2026-10-22. Each rule has an assertion that would fail without it: the budget-cut run must end in under 12 s against a 30 s command; the network note must leave no marker in a pre-push run and must leave one in a plain run; exit 75 must be unrunnable locally and red in CI; a test failure through env-guard must keep its exit code."
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"]
---

# The pre-push run uses the declared suites, keeps to its budget, skips network checks, and counts exit 75 as unrunnable

## Purpose

Checks REQ-0040 in a throwaway repo: `prepush.suite_commands` replaces the note commands, the budget stops the run and lets it pass, `needs: [network]` is skipped only in the pre-push run, exit 75 is unrunnable, and `env-guard.py` turns a matching tool failure into 75 and nothing else.
