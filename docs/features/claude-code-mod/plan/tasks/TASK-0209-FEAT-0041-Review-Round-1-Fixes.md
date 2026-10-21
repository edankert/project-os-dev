---
type: "[[task]]"
id: TASK-0209
aliases: ["TASK-0209"]
title: "FEAT-0041 review round 1: shell edits to untracked files count, a turn that ran no tool leaves no marker, the line follows notes changed between turns, and the model and validator readings are corrected"
status: done
phase: ""
owner: user:edwin
created: 2026-10-21
updated: 2026-10-21
source: ["[[FEAT-0041-Project-Os-Mod]], '## Review', round 1"]
parent: "[[FEAT-0041-Project-Os-Mod]]"
effort: "S"
due: ""
depends: []
blocks: []
related: ["[[TST-0047-A-Claude-Session-Shows-The-Project-Line-And-Names-A-Wrong-Model-And-A-Shell-Edit]]"]
tests: []
---

# FEAT-0041 review round 1 fixes

Round 1 of FEAT-0041's independent review found these in the plugin and its documentation. Each is fixed in the template, and round 2 checks them.

## Definition of Done

- [x] The working-tree fingerprint lives in its own script, `hooks/shared/fingerprint.sh`, and covers untracked files' contents (`git ls-files --others --exclude-standard`), so a second change to an untracked file changes it. A test runs the script against a real scratch repository: a tracked edit, a second edit to an untracked file, a new file in an untracked folder, and nothing changed.
- [x] The marker is written only when the turn ran a tool (`tool.call`), so a turn that only answered leaves none even if someone else changed the tree.
- [x] The line re-reads its facts at a turn's start when `SNAPSHOT.yaml` or `docs/` changed since the last turn ended, and at a turn's end when the turn changed them. A plugin test fails without each.
- [x] `modelKey` drops a parenthesised suffix; a pin of `default` is honoured by any model and `opusplan` by Opus or Sonnet.
- [x] The validator's error count leaves REVIEW-STALE lines out, so one finding is not counted twice once REVIEW-STALE becomes an error.
- [x] `register.ts`'s header says what a turn waits for.
- [x] ADAPTER.md says when `.claude-plugin/types/` is written, as observed, and how to see that the plugin loaded.
- [x] TST-0047 step 4 also edits an untracked file.
- [x] The plugin suite and every template script test pass; the template is synced here and into project-os-cockpit.

## Result

Fixed in project-os 195f398, synced here and into project-os-cockpit.

- `hooks/shared/fingerprint.sh` adds each untracked file's content hash (`git ls-files --others --exclude-standard | git hash-object --stdin-paths`). `tools/scripts/test-plugin-fingerprint.sh`, 13 checks on a real repository, passes; without the untracked-file line, three of them fail: a second edit to an untracked file, a new file in an untracked folder, a second edit to an untracked note.
- Plugin tests: 23 pass (16 before). Each new guard, removed on its own, failed one test: the marker needing a tool, the re-read at stop, the re-read between turns, REVIEW-STALE counted once, the parenthesised suffix, `opusplan`, `default`.
- All 35 template script tests pass; `claude plugin validate` passes with warnings.
