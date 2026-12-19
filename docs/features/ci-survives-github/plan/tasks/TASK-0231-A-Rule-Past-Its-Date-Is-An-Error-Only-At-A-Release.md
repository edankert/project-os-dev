---
type: "[[task]]"
id: TASK-0231
aliases: ["TASK-0231"]
title: "A rule past its cutover date warns at commit and push, and is an error only in a release check"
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

# A rule past its cutover date warns at commit and push, and is an error only in a release check

On 2026-12-19 `validate-docs.sh` fails in 11 of the 27 repos, and in ten of them nobody changed anything: nine rules turned from warnings into errors on 2026-12-17, and waivers expired on dates. The pre-commit hook runs the validator, so every commit in those repos is refused for old findings. Five more rules flip on 2026-12-23 and 2026-12-24.

Edwin, 2026-12-19: "on the cutover date rule, these only needs to be considered when doing a release, they cannot stop a commit or push and should not result in errors."

## Definition of Done
- [x] `validate-docs.py` takes `--release`. Without it, a finding from a rule in the `PROMOTIONS` table is a warning on every date. With it, the finding is an error once the rule's date has passed, as before.
- [x] A waiver past its `waiver_expires:` date is treated the same way: a warning without `--release`, an error with it. Assumption: it is the same kind of failure, a date passing with no change to the repo.
- [x] The pre-commit hook, the Stop hook, the pre-push hook and CI run without `--release`. The release-prep and release-verification skills run `validate-docs.sh --release`.
- [x] ADR-0011 records the change, and the instruction files that describe a dated promotion say the same.
- [x] The template's test scripts pass, with assertions for both modes.

## Notes

- A warning still prints at every commit, so the finding stays visible; it no longer refuses anything.

## Result

2026-12-19: `validate-docs.py --release` exists; without it a rule past its date and an expired waiver warn. `test-ledger-checks.sh` and `test-verdict-model.sh` assert both modes. STATUSES.md, DECISIONS.md and the two release skills say so. ADR-0011 is amended. [[TASK-0234-After-A-Rules-Date-An-Old-Finding-Warns-And-A-New-One-Is-An-Error|TASK-0234]] later narrowed this to old findings only: a new finding past its rule's date is an error again.
