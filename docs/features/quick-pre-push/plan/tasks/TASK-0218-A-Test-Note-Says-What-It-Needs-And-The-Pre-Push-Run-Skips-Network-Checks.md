---
type: "[[task]]"
id: TASK-0218
aliases: ["TASK-0218"]
title: "A test note says what it needs, and the pre-push run skips a check that needs the network"
status: doing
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
- [ ] A TST note may carry `needs: [network, simulator, emulator, device, hardware]`, any subset. TAXONOMY.md lists the values, the test template carries the field, and TESTING.md says what it does.
- [ ] In a pre-push run that runs note commands, a note whose `needs:` meet `prepush.skip_needs` (default `[network]`) is `skipped` with "needs network". A command shared by several notes is skipped only when every one of them is.
- [ ] A run without `--pre-push` ignores `needs:`.
- [ ] `validate-docs.py` reports a `needs:` value TAXONOMY.md does not list.

## Steps
- [ ] Runner
- [ ] Taxonomy, template, TESTING.md, validator
- [ ] Tests in `test-prepush.sh`
