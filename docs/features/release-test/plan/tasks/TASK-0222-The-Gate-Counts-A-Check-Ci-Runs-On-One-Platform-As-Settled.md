---
type: "[[task]]"
id: TASK-0222
aliases: ["TASK-0222"]
title: "The release gate counts a check CI runs on one platform as settled, as release-test.py does"
status: done
phase: ""
owner: user:edwin
created: 2026-10-24
updated: 2026-10-24
source: ["[[ISS-0111-A-Done-Feature-Whose-Check-Ci-Runs-On-One-Platform-Is-Reported-Unsettled]]"]
parent: "[[ISS-0111-A-Done-Feature-Whose-Check-Ci-Runs-On-One-Platform-Is-Reported-Unsettled]]"
effort: "S"
due: ""
depends: []
blocks: []
related: ["[[TASK-0205]]"]
tests: []
---

# The release gate counts a check CI runs on one platform as settled

## Definition of Done
- [x] In `validate-docs.py` and its bundled copy, a helper, `_test_commands`, returns a test note's commands: its `command:`, or every non-empty value of its `commands:` map. The VERIFY loop uses it, so a check with only `commands.android` is settled by CI, like one with `command:`. `_acceptance_is_settled` is not changed: the loop returns before calling it for any test with a command.
- [x] Each of those commands is checked for a name that no longer exists, and a broken one still draws VERIFY-COMMAND.
- [x] `tools/scripts/test-ledger-checks.sh` covers it end to end: a done feature covered by a check with `commands: {app: ...}` and no ledger result draws no VERIFY-ACCEPTANCE, and one whose platform command names a missing file draws VERIFY-COMMAND. Both cases fail with the old code.
- [x] The template change is synced into your-trainer, where FEAT-0110's and FEAT-0112's checks stop being reported unsettled.

## Notes
- A `commands:` value that is empty is already an error (CHECK-COMMANDS), so the helper skips it rather than reporting it twice.
- Risk scan: no trigger applies. No new dependency, setting or path.
