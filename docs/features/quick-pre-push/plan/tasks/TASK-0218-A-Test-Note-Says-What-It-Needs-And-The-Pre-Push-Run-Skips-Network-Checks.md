---
type: "[[task]]"
id: TASK-0218
aliases: ["TASK-0218"]
title: "A test note says what it needs, and the pre-push run skips a check that needs the network"
status: done
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"]
parent: "[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"
effort: "S"
due: ""
depends: ["[[TASK-0217-The-Pre-Push-Run-Uses-The-Declared-Suites-And-Keeps-To-A-Budget]]"]
blocks: []
related: ["[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]"]
tests: ["[[TST-0052-The-Pre-Push-Run-Keeps-To-Its-Budget-And-Blocks-Only-On-A-Real-Failure]]"]
---

# A test note says what it needs, and the pre-push run skips a check that needs the network

your-trainer's TST-0362 reads the live website, and an unpublished site refused a push of 179 commits that did not touch it.

## Definition of Done
- [x] A TST note may carry `needs: [network, simulator, emulator, device, hardware]`, any subset. TAXONOMY.md lists the values, the test template carries the field, and TESTING.md says what it does.
- [x] In a pre-push run that runs note commands, a note whose `needs:` meet `prepush.skip_needs` (default `[network]`) is `skipped` with "needs network". A command shared by several notes is skipped only when every one of them is.
- [x] A run without `--pre-push` ignores `needs:`.
- [x] `validate-docs.py` reports a `needs:` value TAXONOMY.md does not list.

## Steps
- [x] Runner
- [x] Taxonomy, template, TESTING.md, validator
- [x] Tests in `test-prepush.sh`

## Notes

Built in project-os ad7b307.

- `discover()` reads `needs:` at the top level of the frontmatter, inline or as a block list. A shared command is skipped only when every note on it is.
- `validate-docs.py` refuses an unlisted value as TEST-NEEDS. `TEST_NEEDS` is named in `_NON_STATUS_COLLECTIONS`, and the cockpit's bundled copy of the validator was recopied so the two stay identical.
- Follow-up in project-os 608b586: `needs: [network]   # a comment` was read as the one need `[network]`, found when your-trainer's TST-0362 got the field. A flow list followed by a comment is now read as the list, and `test-prepush.sh` writes the comment.
- Evidence: `test-prepush.sh`, the needs and validator assertions.
