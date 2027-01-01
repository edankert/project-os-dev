---
type: "[[test]]"
id: TST-0062
aliases: ["TST-0062"]
title: "A note with a person's words is refused"
status: active
owner: user:edwin
created: 2027-01-01
updated: 2027-01-01
source: ["[[TASK-0246-The-Template-Keeps-No-Words-Of-A-Person-In-Notes]]"]
scope: feature
level: system
entrypoint: "bash ../project-os/tools/scripts/test-owner-words.sh"
command: "bash ../project-os/tools/scripts/test-owner-words.sh"
last_verified: ""
covers: ["[[FEAT-0025-Writing-Rules-For-The-Final-Message-And-Length-Limits]]"]
issues: []
tasks: ["[[TASK-0246-The-Template-Keeps-No-Words-Of-A-Person-In-Notes]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[ADR-0051-Notes-Hold-No-Words-Of-A-Person]]"]
---

# A note with a person's words is refused

## Purpose

This test proves that `OWNER-WORDS` fails a newly written note that quotes a person or reports what a person said, and only counts the same in an older note.

## Procedure

- Run `bash ../project-os/tools/scripts/test-owner-words.sh` from the repo root.

## Expected results

- The script exits zero with 0 failures.
- A plain statement, a screen text after a name, a rule about the owner, code and a short quotation are not reported.
