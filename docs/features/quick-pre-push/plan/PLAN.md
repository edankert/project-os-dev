---
type: "[[plan]]"
title: "Delivery plan: a push waits minutes, not hours"
status: active
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]", "Edwin, 2026-10-22: 'Can you build the suggested implementation to make sure pushing doesn't take this long in the future?'"]
implements: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"]
related: ["[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]", "[[RISK-0009-A-Quicker-Pre-Push-Lets-More-Failures-Reach-CI]]", "[[ADR-0025]]", "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"]
---

<!-- Plans deliberately carry no `id:` / `aliases:`; see docs/__templates__/plan.md. -->
# Delivery plan: a push waits minutes, not hours

After this plan, the pre-push hook in every synced repo runs the suites the repo declares, keeps to a time budget, skips checks that need the network, and lets a broken simulator or emulator through as unrunnable. All code lands in the template, `~/Dev/repos/project-os`. your-trainer then declares its suites in its own SNAPSHOT.yaml, under its own task.

## Where the code goes

All paths are in the template.

- `tools/scripts/run-tests.py`: `--pre-push`, the `prepush:` block, the budget, `needs:` skipping, exit 75, and the `skipped` state.
- `tools/scripts/env-guard.py` (new): wraps a command and turns a known tool failure into exit 75.
- `tools/scripts/hooks/pre-push`: calls `run-tests.py --pre-push`.
- `tools/scripts/test-status.py`: shows `skipped`, and a suite's label.
- `tools/scripts/validate-docs.py`: checks `needs:` values.
- `tools/instructions/TEST-RUNS.md`, `TESTING.md`, `TAXONOMY.md`, `SNAPSHOT.md`, `HOOKS.md`; `docs/__templates__/test.md`; `tools/skills/test-authoring/SKILL.md`.
- `tools/scripts/test-prepush.sh` (new): TST-0052.

## Delivery sequence

1. [[TASK-0217-The-Pre-Push-Run-Uses-The-Declared-Suites-And-Keeps-To-A-Budget|TASK-0217]]: suites and the budget.
2. [[TASK-0218-A-Test-Note-Says-What-It-Needs-And-The-Pre-Push-Run-Skips-Network-Checks|TASK-0218]]: `needs:`.
3. [[TASK-0219-A-Broken-Environment-Exits-75-And-Counts-As-Unrunnable|TASK-0219]]: exit 75 and `env-guard.py`.

Then the change note, the template synced into this repo and into your-trainer, and your-trainer's `prepush:` block.

## Decisions taken while planning

- **Only the pre-push run changes.** `run-tests.py` without `--pre-push` reads neither `prepush:` nor `needs:`, so CI and a run by hand check exactly what they checked before. CI stays the verdict (ADR-0025). Exit 75 is the one change everywhere, because a command that says its environment was broken has no verdict in any mode.
- **The budget lets the push go.** A budget that refused the push would still hold the push hostage, only for less time. What the budget cut is listed, and CI runs it.
- **The default budget is 15 minutes** and the default skipped need is `network`. A repo without a `prepush:` block still gets both, so every repo's push is bounded after the sync, with nothing to declare.
- **A skipped command is its own state, `skipped`**, not `waiting`, so a finished run never looks as if it is still going. Format version 1 gains the state; readers already show a state they do not know as its own word (TEST-RUNS.md).
