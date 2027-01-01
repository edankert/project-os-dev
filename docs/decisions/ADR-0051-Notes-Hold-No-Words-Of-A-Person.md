---
type: "[[adr]]"
id: ADR-0051
aliases: ["ADR-0051"]
title: "Notes state what was decided in plain words and hold no words of a person"
status: accepted
owner: user:edwin
created: 2027-01-01
updated: 2027-01-01
source: ["Chat, 2027-01-01, after the notes of one plugin project were cleared before publication"]
decision: "A note states what was decided, reported or required in plain words of its own, and holds no quote of a person who works on the project. validate-docs.py checks it as OWNER-WORDS."
context: "Notes in private repositories may be published later, and held the words people typed."
alternatives: []
consequences: []
supersedes: ""
superseded: ""
amends: ""
related: ["[[TASK-0246-The-Template-Keeps-No-Words-Of-A-Person-In-Notes]]"]
---

# Notes state what was decided in plain words and hold no words of a person

## Rule
A note states what was decided, reported or required in plain words of its own, with the date and, where it matters, the version and the device; it holds no direct quote of a person who works on the project and does not say that a person said, asked, wanted or chose something.

## Domain
Every text that can become public: notes, `SNAPSHOT.yaml`, `CLAUDE.md`, comments in code, commit messages, release pages. Private repositories count, since they may be published later. Screen texts, log lines, error messages, file names, quotations from outside documentation, and a full name in a licence, README or author field stay as they are.

## Conformance
The rule is stated in `tools/instructions/WRITING.md`, "No words of a person", with an example. `validate-docs.py` reports `OWNER-WORDS` over every note under `docs/` ([[TST-0062-A-Note-With-A-Persons-Words-Is-Refused]]). When the rule and a note disagree, the note is rewritten. The check reads notes only: code comments, commit messages and `SNAPSHOT.yaml` rely on the person or agent writing them.

## Context
Agents were told in several places to copy a person's words into a note: the reported callout of an issue, the intake playbooks, the handoff checklist. The cockpit also writes an answer from its bar into the decision record as it was typed. A note also must hold no real postal address, phone number, e-mail address, server address or login; example values are used instead. No check covers contact data.

## Decision
The rule above. Every instruction that asked for literal words now asks for plain words. An agent rewrites a decision record the cockpit wrote before committing it.

The check reports four things: the quoted callout for a report; an unrewritten accept or decline record line; a person's name followed in the same sentence by a quotation of four words or more that a colon, comma or dash introduces, or that stands right after the name; and a name followed by a verb of saying or wishing. Names come from `owner: user:<name>` fields, plus the words for the owner, which count with past verbs only, because a rule such as what to do when the owner asks is not a report.

**Old notes.** A finding is an error in a note created or updated on or after the day the rule reached the repository (the later of 2027-01-01 and the first commit of that repository's validator holding the rule, as ADR-0048 does for other rules). Findings in other notes are counted in one line. No list of old findings is kept. An old note that is edited for any reason must then be rewritten.

## Alternatives
- Warn with a promotion date (ADR-0011). Rejected: every repository would turn red on that date for notes nobody is editing.
- Rewrite only at publication. Rejected: the words come back with each new note.

## Consequences
- The check is a heuristic. A sentence that describes this rule, or a quoted file after a name and a colon, can be reported; rewording it clears it.
- A record the cockpit writes makes the next validator run fail until it is rewritten. Changing what the cockpit writes belongs to project-os-cockpit.
