---
type: "[[issue]]"
id: ISS-0111
aliases: ["ISS-0111"]
title: "A done feature whose acceptance check CI runs on one platform is reported unsettled, because the gate reads only command: and not commands:"
status: fixed
phase: ""
owner: user:edwin
created: 2026-10-24
updated: 2026-10-24
source: ["your-trainer PHASE-021 close-out, 2026-10-24: FEAT-0110 and FEAT-0112 drew VERIFY-ACCEPTANCE for TST-0652, TST-0654, TST-0655 and TST-0657, which release-test.py counts as automated", "Edwin, 2026-10-24: '2. fix the checks in project-os-dev'"]
reported_by: agent
question: ""
severity: medium
component: "validator"
parent: ""
related: ["[[ISS-0108-The-Release-Gate-Blocks-On-Every-Hand-Run-Check]]"]
tests: []
tasks: ["[[TASK-0222]]"]
---

# A done feature whose check CI runs on one platform is reported unsettled

## Problem

The validator and the release test disagree about a check that names its command per platform. A check with `commands: {android: "..."}` is run by CI on Android, and `release-test.py` counts it as automated there, so it is never on the Android sheet. The validator's VERIFY-ACCEPTANCE gate does not see it as automated. It reads only `command:`, so it looks for a ledger result instead, finds none, and reports the feature unsettled.

your-trainer hit this closing PHASE-021. FEAT-0110 and FEAT-0112 could not reach `done` while TST-0652, TST-0654, TST-0655 and TST-0657 were "not settled", although each one's Android command runs in CI and none is owed by hand.

## Cause

`validate-docs.py`, the VERIFY loop: `has_value(fm.get("command"))` decides whether a linked test is settled by CI. `commands:` arrived later, with TASK-0205 (ISS-0108), and the gate was not taught it.

## Expected

A check that names a non-empty command for any platform in `commands:` is settled by CI, as one with `command:` is. Its commands are checked for names that no longer exist, as `command:` is (VERIFY-COMMAND). This matches the gate's ledger rule, which already settles a check on a pass from any one platform.

## Next Actions

- [x] TASK-0222: the gate reads `commands:` as well as `command:`, with tests.
