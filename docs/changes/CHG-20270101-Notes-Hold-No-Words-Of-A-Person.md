---
type: "[[change]]"
id: CHG-20270101-Notes-Hold-No-Words-Of-A-Person
title: "Notes state what was decided in plain words, and the validator checks it"
status: merged
owner: user:edwin
created: 2027-01-01
updated: 2027-01-01
source: ["[[TASK-0246-The-Template-Keeps-No-Words-Of-A-Person-In-Notes]]"]
commit: "project-os 978ea2e, 51ed93b, d361d2a, 28d4bd7"
pr: ""
impacts: ["tools/instructions/WRITING.md","tools/instructions/LIFECYCLE.md","tools/instructions/DECISIONS.md","tools/instructions/HANDOFF.md","tools/instructions/OBSIDIAN.md","docs/__templates__/issue.md","docs/__templates__/SCHEMAS.md","tools/skills/issue-intake/SKILL.md","tools/skills/ad-hoc-intake/SKILL.md","tools/scripts/validate-docs.py","tools/scripts/test-owner-words.sh"]
platforms: []
issues: []
features: ["[[FEAT-0025-Writing-Rules-For-The-Final-Message-And-Length-Limits]]"]
reviewed_by: ""
review_date: ""
review_verdict: ""
related: ["[[ADR-0051-Notes-Hold-No-Words-Of-A-Person]]","[[TASK-0246-The-Template-Keeps-No-Words-Of-A-Person-In-Notes]]","[[TST-0062-A-Note-With-A-Persons-Words-Is-Refused]]"]
---

# Notes state what was decided in plain words, and the validator checks it

## Summary

Agents no longer copy a person's words into notes. The validator fails a newly written note that does. Pushed in project-os and synced to project-os-dev on 2027-01-01. Other repositories get it with their next sync.

## What changed

- The rule is in `WRITING.md`, "No words of a person" ([[ADR-0051-Notes-Hold-No-Words-Of-A-Person]]). Issue intake, ad-hoc intake, the handoff checklist and the decision record now ask for plain words.
- `validate-docs.py` reports `OWNER-WORDS`. It is an error in a note created or updated since the rule reached the repository, and a count for older notes.

## What you may notice

- After a sync, editing an old note that holds a quote makes the validator fail until the quote is rewritten.
- After an answer from the cockpit's bar, the run fails until the record is rewritten.

## Impact

- No screen changed: this repository has no screens.

## Risk scan

One trigger applies: a changed contract. The cockpit writes decision records that the validator now refuses until rewritten, and its bundled validator does not have the check. Both are stated in ADR-0051. No new dependency, setting, credential or licence.

## Documentation Coverage (All Types Considered)

- features: not-applicable
- requirements: not-applicable
- tasks: new
- issues: not-applicable
- tests: new
- workflows: not-applicable
- decisions: new
- risks: not-applicable
- changes: new
- snapshot: updated
