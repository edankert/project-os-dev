---
type: "[[task]]"
id: TASK-0234
aliases: ["TASK-0234"]
title: "After a rule's date, a finding the repo already had warns and a new finding is an error"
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

# After a rule's date, a finding the repo already had warns and a new finding is an error

TASK-0231 went too far. It made every finding of a rule past its date a warning outside the release check, new ones included. Edwin, 2026-12-19, after seeing that: "I was only considering the old findings, new findings need to be addressed." His earlier sentence still holds for the old ones: "these only needs to be considered when doing a release, they cannot stop a commit or push and should not result in errors."

So a rule in the validator's `PROMOTIONS` table behaves like this once its date has passed:

| Finding | At a commit, a push and in CI | Under `validate-docs.sh --release` |
|---|---|---|
| The repo already had it when the date passed ("old") | warning | error |
| It appeared after that ("new") | error | error |
| Listed under `gates:` in `tools/GRANDFATHERED.yaml` (exempt, as before) | warning | warning |

Before its date a rule warns everywhere, as now. An expired waiver stays as TASK-0231 built it: a warning outside the release check, because an expiry is a date passing on a note that already existed.

## How the validator tells old from new

This is my proposal; Edwin has not seen the mechanism, only the behaviour above.

- `tools/GRANDFATHERED.yaml` gets a second section, `old:`, with one list of item ids per rule: the findings the repo had when that rule's date passed.
- `python3 tools/scripts/grandfather.py --old` writes it. For each rule past its date that has no list yet, it records every finding the validator reports for that rule now, even when there are none (an empty list).
- A rule past its date with **no list yet** warns for every finding. Reason: a date passing must never turn a repo red by itself, which is what happened on 2026-12-17. The validator prints one line saying the list is missing and how to write it.
- Once the list exists, a finding not in it is new, and is an error.
- The pre-commit hook runs `grandfather.py --old` and stages the file when it changed, as it already does for `SNAPSHOT.yaml`. So the first commit after a rule's date records the old findings, and from the next change on a new finding is refused. CI and the pre-push check never write; they read the committed file.
- An entry is removed by hand when its finding is cleared. A list never grows: `--old` does not touch a rule that already has one.

## Definition of Done
- [x] `promotion_emit` in `tools/scripts/validate-docs.py` implements the table above. Call sites that pass no item id (`{}`, `None`) get a stable key, or are documented as always-new with the reason.
- [x] `grandfather.py --old` writes the `old:` section and leaves `gates:` and existing `old:` lists untouched. It works in a repo with no `tools/GRANDFATHERED.yaml`.
- [x] The pre-commit hook runs it and stages the file. A repo with no rule past its date gets no file and no change.
- [x] Tests, each setting the date itself and reading no clock: a rule past its date with no list warns and exits 0; after `--old`, the recorded finding warns and a second, new finding is an error and exits non-zero; under `--release` the recorded finding is an error; a `gates:` entry warns under `--release`; an expired waiver still warns outside `--release`.
- [x] `STATUSES.md` ("Grandfathering"), `DECISIONS.md` and the two release skills say the rule as the table has it. The header comment that `grandfather.py` writes into the file describes both sections.
- [x] Every template test script passes, `generate-adapters.py --check` is current, and the word budgets hold.
- [x] The new validator, run over the 27 repos under `~/Dev/repos`, turns none red that passes today; report the count.

## Outcome

The validator now splits a rule's findings in two once the rule's date has passed. A finding listed under `old:` in `tools/GRANDFATHERED.yaml` warns at a commit, a push and in CI, and any other finding of that rule is an error. Under `validate-docs.sh --release` every finding of the rule is an error, and an item under `gates:` still warns everywhere. Built in the template repo (`~/Dev/repos/project-os`) as commit e4ad1d8, pushed, with CI green: https://github.com/edankert/project-os/actions/runs/50513140428. Synced into project-os-dev the same day. The task links no test, so its evidence is the template test scripts: `test-old-findings.sh` (39 + 3 assertions), `test-ledger-checks.sh` (54 + 3), `test-verdict-model.sh` (41) and every other `test-*.sh`, also run in a copy holding only tracked files.

- `promotion_emit` in `tools/scripts/validate-docs.py` takes an optional `key`, which is how the finding is written in the `old:` list. Every call site has one: the six that passed no item id now pass a file path or "note: field" key. Keys never carry a line number. A finding that names several things, such as an index missing three entries, passes one key per thing and is old only when all of them are listed.
- `python3 tools/scripts/grandfather.py --old` writes a list for each rule past its date that has none, and writes nothing otherwise. It imports the repo's own validator and reads the keys the run recorded, so the validator itself still writes no file. `--write` now keeps the `old:` section.
- The pre-commit hook runs `--old` before validating and stages the file when it was written.
- Tests: new `tools/scripts/test-old-findings.sh` (39 + 3 assertions); `test-ledger-checks.sh` and `test-verdict-model.sh` gained old-list cases. The whole template suite passes.
- Fleet: the new validator, run read-only over the 27 repos under `~/Dev/repos`, passes 26. project-os-dev fails with two COUNTER/METRICS errors about this note itself, which the validator at the template's HEAD reports too; the pre-commit sync clears them. 20 repos print the line saying a rule has no old list yet.
