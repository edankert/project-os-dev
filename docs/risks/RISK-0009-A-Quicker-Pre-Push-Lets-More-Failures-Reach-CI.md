---
type: "[[risk]]"
id: RISK-0009
aliases: ["RISK-0009"]
title: "A pre-push run that checks less lets more failures reach the remote, where only CI catches them"
status: open
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]] risk scan"]
likelihood: medium
impact: medium
mitigation: ["Each skipped or unrunnable command is printed by the hook and kept in the progress file, so the person pushing sees what CI still has to answer", "The hook tells the agent to run ci-status.py --wait, and session start names a red CI run (FEAT-0042)", "CI's behaviour is unchanged: it runs every command, and an unrunnable test still fails CI"]
related: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]", "[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]", "[[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]"]
---

# A quicker pre-push lets more failures reach CI

## Description

Before FEAT-0043 the pre-push hook ran every note's command, however long that took, and refused the push on any failure. Now it runs the declared suites within a budget, skips checks that need the network, and lets a broken environment through. A failure in a command the hook cut or skipped reaches the remote, and CI is the first thing to see it. A bad environment exit (75) wrongly matched by `env-guard.py` could also hide a real failure locally.

## Mitigation

- The hook prints each skipped and unrunnable command, and the progress file keeps them with a reason.
- After the push the hook points at `ci-status.py --wait`, and session start names a red CI run until a later run is green (FEAT-0042).
- CI runs every command, as before, and treats an unrunnable test as a red build.
- `env-guard.py` turns a failure into 75 only when the output matches one of its patterns, and those patterns name tool failures that happen before any test runs.
