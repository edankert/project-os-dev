---
type: "[[risk]]"
id: RISK-0010
aliases: ["RISK-0010"]
title: "A second run in CI can hide a real defect that fails only some of the time"
status: open
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]] risk scan"]
likelihood: medium
impact: medium
mitigation: ["run-tests.py names every flaky command at the end of the run", "Each flaky command gets a GitHub warning annotation on the run's summary page", "PROJECT_OS_CI_RETRIES=0 turns the retry off for a repo that wants every failure to be red", "Local and pre-push runs do not retry, so the author still sees the first failure"]
related: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]", "[[TASK-0227]]", "[[ADR-0025]]", "[[RISK-0009-A-Quicker-Pre-Push-Lets-More-Failures-Reach-CI]]"]
---

# A second run in CI can hide a real defect that fails only some of the time

## Description

After TASK-0227, a test command that fails in CI runs again, and a pass on the second run turns the build green. Some intermittent failures are real defects in the product, such as a race between two threads or a file closed too early. Those would no longer turn CI red, so nobody might look at them.

The retry also costs time. In a repo that declares `ci.suite_command`, the whole suite runs again on a red run, which can double the length of the tests job. It adds one environment variable, `PROJECT_OS_CI_RETRIES`, which is a new setting each repo can carry.

## Mitigation

- At the end of the run, `run-tests.py` names every command that failed once and passed on the second run.
- Each one also gets a GitHub warning annotation, which shows on the run's summary page even when the run is green.
- The progress file records the flaky command, so `ci-status.py` and the cockpit's Tests page can show it later.
- `PROJECT_OS_CI_RETRIES=0` turns the retry off.
- Local and pre-push runs do not retry, so the author sees the first failure.

## Triggers

- The same test is named as flaky in several runs in a row.
- A defect reaches a release that a test had caught once and then passed on the second run.
- The tests job takes noticeably longer on red runs than on green ones.
