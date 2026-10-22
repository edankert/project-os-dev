---
type: "[[change]]"
id: CHG-20261022-A-Push-Waits-Minutes-Not-Hours
title: "The pre-push run keeps to a budget, runs the suites a repo declares, skips network checks, and counts a broken simulator as unrunnable"
status: merged
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"]
commit: "project-os ad7b307, 608b586"
pr: ""
impacts: ["tools/scripts/run-tests.py", "tools/scripts/env-guard.py", "tools/scripts/test-status.py", "tools/scripts/hooks/pre-push", "tools/scripts/validate-docs.py", "tools/instructions/HOOKS.md", "tools/instructions/SNAPSHOT.md", "tools/instructions/TAXONOMY.md", "tools/instructions/TESTING.md", "tools/instructions/TEST-RUNS.md", "tools/skills/test-authoring/SKILL.md", "docs/__templates__/test.md", "SNAPSHOT.yaml prepush:"]
platforms: []
issues: []
features: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"]
reviewed_by: ""
review_date: ""
review_verdict: ""
related: ["[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]", "[[RISK-0009-A-Quicker-Pre-Push-Lets-More-Failures-Reach-CI]]", "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
---

# A push waits minutes, not hours

## Summary

After its next template sync, a project-os repo's pre-push hook finishes within 15 minutes, and refuses a push only when a test it ran failed. Before, it ran every test note's command one after another, however long that took: your-trainer's took 2.5 hours on 2026-10-22, and was refused for a simulator crash and an unpublished website.

What changed for someone using a synced repo:

- **The hook has a budget**, 15 minutes unless `SNAPSHOT.yaml`'s `prepush.budget_minutes` or `PROJECT_OS_PREPUSH_BUDGET` says otherwise. When it runs out, the running command is stopped, the rest are marked skipped, and the push goes ahead. The hook prints what it skipped; CI runs it.
- **A repo can declare its suites** in `prepush.suite_commands`. The hook then runs those, once each, in place of every note's command.
- **A check that needs the network is skipped before a push.** A test note says so with `needs: [network]`. Other values are `simulator`, `emulator`, `device` and `hardware`, and `prepush.skip_needs` chooses which to skip.
- **Exit 75 means the environment was broken**, and counts as unrunnable in every run. `tools/scripts/env-guard.py --preset xcodebuild -- ...` turns a simulator that would not boot, or a test runner that crashed before connecting, into 75. `--preset android-device` does the same for a missing or offline device.
- **CI is unchanged.** A run without `--pre-push` reads neither `prepush:` nor `needs:`.
- **A command ending in a single quote** now keeps it: the runner unquotes `command:` as YAML does.

## Impact

- No screen changed. The test-status terminal view shows a skipped command as `–`. The cockpit's Tests page shows `skipped` as a word until it gets a symbol of its own.

## What a project does by hand

- **Declare the suites**, when its notes run many slow, filtered commands: `prepush: { suite_commands: [...] }` in `SNAPSHOT.yaml` (`tools/instructions/SNAPSHOT.md`, `prepush`).
- **Mark checks that read a live service** with `needs: [network]`.
- **Wrap simulator and emulator runs** in `env-guard.py`.
- **project-os-cockpit** recopies `tools/scripts/validate-docs.py` into `src/project_os_cockpit/validate_docs_bundled.py` at its next sync, as `test_bundled_validator_matches_the_canonical_one` requires. The template's `tools/cockpit/` copy was recopied in ad7b307.

## Documentation Coverage (All Types Considered)

- features: new (FEAT-0043)
- requirements: new (REQ-0040)
- tasks: new (TASK-0217 to TASK-0219)
- issues: not-applicable
- tests: new (TST-0052)
- workflows: not-applicable
- decisions: not-applicable; ADR-0025 holds, because CI's run is unchanged and is still the verdict
- risks: new (RISK-0009)
- changes: new (this note)
- snapshot: updated
