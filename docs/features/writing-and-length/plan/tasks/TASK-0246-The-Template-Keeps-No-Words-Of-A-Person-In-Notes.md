---
type: "[[task]]"
id: TASK-0246
aliases: ["TASK-0246"]
title: "The template keeps no words of a person in notes"
status: done
phase: "[[PHASE-0003]]"
owner: user:edwin
created: 2027-01-01
updated: 2027-01-01
source: ["Chat, 2027-01-01"]
parent: "[[FEAT-0025-Writing-Rules-For-The-Final-Message-And-Length-Limits]]"
effort: M
depends: []
related: ["[[ADR-0051-Notes-Hold-No-Words-Of-A-Person]]"]
tests: ["[[TST-0062-A-Note-With-A-Persons-Words-Is-Refused]]"]
---

# The template keeps no words of a person in notes

## Definition of Done
- [x] `WRITING.md` states the rule of [[ADR-0051-Notes-Hold-No-Words-Of-A-Person]] with an invented example, and `LIFECYCLE.md` names it in one line.
- [x] Every place that asked for literal words asks for plain words: the issue template, `SCHEMAS.md`, issue intake, ad-hoc intake, `DECISIONS.md`, `OBSIDIAN.md`, `HANDOFF.md`, the close-out hook and the planner's text. A prompt handed to a helper is still passed on as it is.
- [x] `DECISIONS.md` says to rewrite a decision record the cockpit wrote before committing it.
- [x] `validate-docs.py` reports `OWNER-WORDS`, with tests.
- [x] The template's own notes, instructions and scripts hold no quote of the owner outside `tools/cockpit/`.
- [x] Adapters regenerated.

## Notes

`tools/cockpit/` was not touched. It comes from project-os-cockpit (`tools/cockpit/CANONICAL_SHA`), including its bundled copy of the validator, which does not have the new check and whose comments still hold quotes.

The template's edits were made before these notes were written, which is the wrong order.

`rule_arrived_here` cached an empty answer when a sync was not yet committed, and kept it after the commit. Fixed here, since the new rule reads it.
