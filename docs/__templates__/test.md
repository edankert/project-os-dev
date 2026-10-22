---
type: "[[test]]"
id: TST-0000
title: ""
status: ready
owner: unassigned
created: 2026-01-27
updated: 2026-01-27
source: []
scope: feature
level: system       # values: tools/instructions/TAXONOMY.md, `level` (tests)
entrypoint: ""
command: ""         # a runnable check; when set, the note records no verdict (tools/instructions/STATUSES.md, [[test]]; ADR-0025)
# needs: [network]   # optional, with a command: what it needs beyond the commit; the pre-push run skips network checks (tools/instructions/TAXONOMY.md, `needs`)
last_verified: ""    # manual tests only (no `command:`) — date the procedure was last performed; goes stale
covers: []           # THE verification link (ADR-0032): [[FEAT-...]] / [[ISS-...]] / [[REQ-...]]. One direction, one encoding.
issues: []           # context only — what this test VERIFIES goes in covers:
tasks: []
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: []
# level: acceptance only; delete on an executable test. Fields explained in SCHEMAS.md, test.md ("Acceptance fields").
area: ""             # the human grouping, one section's worth of related checks; the verdict lives in the release ledger, not here (ADR-0037)
# kind: feature      # optional: feature or regression, in place of the kind covers: gives; never beside a command: (tools/instructions/TESTING.md, "The three test kinds")
after: []            # optional: checks that should have passed before this one is tested; orders the release test sheet and gates nothing (tools/instructions/TESTING.md, "The release test", rule 4)
# readiness_for:     # optional on an acceptance check without a usable section procedure; name platforms with a preparation or decision reason (TESTING.md, "The release test", rule 5)
#   ios: { kind: decision, reason: "Name the missing action or decision.", issue: "ISS-0000", result: question }
---

# <Test>

## Purpose
<What does this test verify?>

> **Status is evidence, not intent.** Who writes a test's status, and what a `command:` changes, is stated once in `tools/instructions/STATUSES.md` `[[test]]`; `python3 tools/scripts/run-tests.py --filter TST-####` reproduces an executable test's run locally without writing anything.

<!-- level: acceptance ONLY — delete these four headings on any other test, and delete Procedure/Expected results below on an acceptance check. The shape and the reason are stated once in tools/instructions/TESTING.md, "A check is testable by a stranger". -->

## Setup
<The state the test needs, and *the cheapest way to reach it*. If a developer toggle, a mock, or a bundled fixture produces the state, name it. This is the line that decides whether the check ever gets tested.>

## Steps
1. <Numbered, one action each, in the order a person performs them.>

## Expect
- <What must be observable, one line per assertion, in the words the surface uses. A code symbol may follow the observable name; it may not replace it.>
- [android] <Where the result differs by platform, one line per platform, starting with the platform's name in brackets. A line with no name holds on every platform.>
- [ios] <The same assertion as the iOS page must print it.>

## Not this check
- <The boundary. What a reader might reasonably think this covers, and which check actually covers it.>

<!-- end of the acceptance-only block. Provenance — where the check came from, what migration moved it, which audit split it out — goes BELOW the procedure under its own heading, or into frontmatter. It is about the note, not about the release test. -->

## Procedure
- <step-by-step>

## Expected results
- <observable outcomes>

## Evidence (fill after running)
- <paths/log excerpts/screenshots/etc>

## Adequacy (who verifies this test?)
- <For automated tests guarding a fix: evidence the test fails when the fix is reverted/broken (mutation result, revert-run, or reasoning). A test that cannot fail does not guard.>
