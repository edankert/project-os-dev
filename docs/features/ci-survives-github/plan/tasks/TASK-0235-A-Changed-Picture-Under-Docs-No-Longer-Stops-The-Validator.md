---
type: "[[task]]"
id: TASK-0235
aliases: ["TASK-0235"]
title: "A changed picture under docs/ no longer stops the validator"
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

# A changed picture under docs/ no longer stops the validator

The fleet sync of 2026-12-19 left the old validator in seven Supernote repos. Each carries the same three-line local change to `tools/scripts/validate-docs.py`, so the sync reported the file as diverged and did not replace it. Those repos therefore did not get the rule that an old finding past its date only warns (TASK-0234).

The local change fixes a real defect in the template. The check that warns about an edit to a released ticket (`validate_frozen_edits`) reads every changed file under `docs/` as text. A changed picture there is not text, and the validator stopped with "internal error: 'utf-8' codec can't decode byte 0x89". The Supernote repos keep screenshots beside their notes (their TASK-0051, 2026-12-18).

## Definition of Done
- [x] The template's check skips a changed file under `docs/` that is not a `.md` note.
- [x] `test-frozen-edit.sh` changes a picture that existed at the release and asserts the validator still passes. It failed before the fix with the message above; 16 assertions pass after it.
- [x] The template is pushed and its CI is green: https://github.com/edankert/project-os/actions/runs/50515911914.
- [x] The Supernote repos that have commits take the template's `validate-docs.py`, which now holds their change.

## Result

The template's validator skips a changed file under `docs/` that is not a `.md` note, in project-os 306770c (synced here as part of 81d8a86). `test-frozen-edit.sh` passes 16 assertions, and the template's run is green: https://github.com/edankert/project-os/actions/runs/50515911914.

The fleet sync finished while this was closed out: `/Users/Edwin/Dev/repos/supernote-tone-fill/tools/scripts/validate-docs.py` is byte-identical to the template's. Only that one repo was compared.
- Landed in project-os 306770c.
