---
type: "[[task]]"
id: TASK-0236
aliases: ["TASK-0236"]
title: "A manual test that went stale warns outside the release check"
status: done
phase: ""
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
parent: "[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"
effort: "XS"
due: ""
depends: []
blocks: []
related: []
tests: []
---

# A manual test that went stale warns outside the release check

A manual test counts as stale 90 days after its `last_verified:`. From that day every finished feature, task or issue that links it is a `VERIFY` error: "is passing yet stale (last_verified over 90 days ago)". Nobody changed anything; a date passed. Edwin's rule of 2026-12-19 for such findings: "these only needs to be considered when doing a release, they cannot stop a commit or push and should not result in errors."

Found during the fleet sync of 2026-12-19. project-os-deck's commit, exported with no git history as GitHub's runner sees it, fails with 9 such errors, all from TST-0037 (`last_verified: 2026-09-09`, stale since 2026-12-08). Its working tree passes, because there the validator hides findings about notes finished before the last release, which it reads from git tags. That difference between the working tree and CI is a separate defect and is not fixed here.

## Definition of Done
- [x] In `tools/scripts/validate-docs.py`, the `VERIFY` finding for a linked manual test that is passing but stale goes through `dated_emit`: a warning at a commit, a push and in CI, the error it is today under `--release`. The other `VERIFY` findings (test not found, test not passing) are unchanged.
- [x] A test in `tools/scripts/test-verdict-model.sh` (or the script that fits best) sets the date itself and asserts both modes.
- [x] `STATUSES.md` "Grandfathering" names the stale manual test beside the expired waiver, in the sentence about dates. No new paragraph.
- [x] Every template test script passes and `generate-adapters.py --check` is current.

## Result

A manual test that went stale now prints a `VERIFY` warning at a commit, a push and in CI, and the validator exits 0. In the release check, `validate-docs.sh --release`, it is still an error. The line in `validate-docs.py` now wraps the old emitter in `dated_emit`; "test not found" and "test not passing" are unchanged.

- Test: `tools/scripts/test-verdict-model.sh`, case 3d, sets `last_verified:` to 91 days before today, one day past the 90-day window. It asserts a `WARN` line, no `ERROR` line and exit 0 without `--release`, and an `ERROR` line and a non-zero exit with it. The script went from 41 to 45 assertions, all passing. With the old emitter put back, the three commit-time checks fail.
- `STATUSES.md` "Grandfathering": the sentence about the expired waiver now also names a passing manual test past the staleness window. No new paragraph; `generate-adapters.py` rewrote `.cursor/rules/statuses.mdc`, and `--check` reports all 75 artifacts current.
- All 41 `tools/scripts/test-*.sh` scripts and `test-retention.py`, `test-release-test-preparation.py` and `test-release-ride.py` pass; `bash tools/scripts/validate-docs.sh` is OK.
- project-os-deck's HEAD, exported with `git archive` and validated with the new validator and `PROJECT_OS_NO_CACHE=1`, went from "FAIL (12 errors)" to "FAIL (3 errors)". The nine stale-manual-test errors are now warnings. The three left are `CHECK-SUBJECT` errors for three other manual tests in the deck's own repo (numbered 88, 89 and 100), which the deck's `old:` list for that rule (empty) does not name. They are not about dates and are not fixed here.
- Landed in project-os 67c5243. Evidence: `test-verdict-model.sh` 45 assertions, every other template test script passes, and the template's run is green: https://github.com/edankert/project-os/actions/runs/50515911914.
