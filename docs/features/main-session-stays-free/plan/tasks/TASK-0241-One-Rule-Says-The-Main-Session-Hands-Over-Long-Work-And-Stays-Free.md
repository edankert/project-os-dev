---
type: "[[task]]"
id: TASK-0241
aliases: ["TASK-0241"]
title: "One rule says the main session hands over long work and stays free to talk"
status: done
phase: ""
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
parent: "[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"
effort: "M"
due: ""
depends: []
blocks: ["[[TASK-0243-The-Main-Session-Is-Warned-When-It-Starts-Editing-Code-Itself]]"]
related: ["[[REQ-0026]]", "[[TASK-0103]]"]
tests: ["[[TST-0057-The-Hand-Over-Rule-Is-Stated-Once]]"]
---

# One rule says the main session hands over long work and stays free

Writes the rule in the template's `LIFECYCLE.md` and makes every other text agree with it. The reasons are in [[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work|FEAT-0046]], "Decisions".

## Definition of Done

- [x] `LIFECYCLE.md`, "Execution", starts with the rule under "The text" below, and the cuts listed there are made. `test-word-budgets.sh` passes with its budgets unchanged.
- [x] `ADAPTER.md`, "Who does the work", links the rule and keeps only which helper does which work, what to pass along, and the duty to read the diff and the test output. Its paragraph on HC-008 no longer gives a threshold.
- [x] `generate-adapters.py`: the `implementer`'s description says "longer than about two minutes". The `planner`'s point 4 says an implementer builds the plan, not the main loop. The adapters are regenerated, Codex's and Cursor's included.
- [x] `model-routing-hint.sh` (HC-008), execution state: work over about two minutes goes to a background helper, then the turn ends. In the planning states it no longer says to keep reading the code while the `planner` works. Every state stays within 600 characters.
- [x] `handover-reminder.sh` (HC-013) also says to run the helper in the background and end the turn. It still counts 15 calls.
- [x] `HOOKS.md`, HC-008 and HC-013, link the rule in `LIFECYCLE.md`. HC-013 says that its 15 calls stand in for the two minutes a hook cannot measure.
- [x] `ESTIMATES.md`, first rule: "A job", not "A turn", expected to take over about five minutes.
- [x] `inbox-triage/SKILL.md` gives the reason for the inbox that `LIFECYCLE.md` loses.
- [x] No file under `tools/`, `.claude/`, `.codex/` or `.cursor/` says "ten tool calls". The copies of the hint in the plugin's tests are updated.
- [x] `test-pause-rule.sh` checks the rule, the "not a pause" words, the one-writer sentence, and that "ten tool calls" is gone. `test-hooks.sh` and `test-handover.sh` check the new messages. Every `test-*.sh` script and the plugin tests pass.

## The text

At the start of "Execution":

> The main session stays free to talk: it answers, plans, hands over and checks. Work over about two minutes goes to a background helper (`../adapters/claude-code/ADAPTER.md`, "Who does the work"); then end the turn (not a pause). One helper at a time writes in a repository, any number read; a second writing job waits, and you tell the user.

This draft was tried on a copy of the template on 2026-12-29: `LIFECYCLE.md` had 998 words and the Cursor copy 1,035 of 1,040. The word-budget, pause-rule and writing-rules tests passed.

What changes to make room:

| In `LIFECYCLE.md` | Change | Where the content stays |
|---|---|---|
| "Each rule is stated once" | cut | REQ-0027 |
| "Bases views are for people" | cut | `SNAPSHOT.md` |
| "Statuses" section | cut | Close-out step 1 names `STATUSES.md` |
| The inbox's reason | moved | `inbox-triage/SKILL.md` |
| Preflight, first line and "Questions need none." | merged: "When a prompt implies work, not only a question:" | same place |
| "Run a command over four minutes…" | shortened: "A helper backgrounds a command over four minutes and checks it at least every four (`TEST-RUNS.md`). Reason: its cache expires after five idle minutes." | same place |
| "A turn likely to exceed five minutes", "your own speed" | "A job likely to exceed five minutes", "your speed" | same place |
| "the threshold for asking is … step 1", under "Scope of a change" | cut | Preflight step 1 links the same place |
| "Snapshot retention" section | merged into Close-out step 2: "Update the snapshot's curated fields: focus, membership, relationships; keep only active and recent items (`SNAPSHOT.md`)." | same file |
| "that result is part of the scan" | cut | `risk-scan/SKILL.md`; check, and add it there if missing |

## Notes

- The four-minute rule now speaks of a helper only. A main session that polls a command every four minutes is not free to talk, and its cache lasts an hour (`TEST-RUNS.md`, "Long commands").
- "Writes in a repository" includes the `planner` and the `closer`, which write notes. The main session may still write notes itself, but not a file a helper is working on.
- Two parallel reviewers count as readers. Their test edits in a shared folder are [[ISS-0085]], which stays open.
- Commit in project-os only when all three tasks are done. Do not push or sync.

## Outcome

Built on 2026-12-29, committed in project-os `1da37df`, not pushed and not synced. `LIFECYCLE.md` has 998 words and `.cursor/rules/lifecycle.mdc` 1,035; the budgets are unchanged. `test-pause-rule.sh` (21 assertions), `test-word-budgets.sh` (3), `test-hooks.sh` (136), `test-handover.sh` (153) and the plugin tests (56) passed.

Each cut was checked against its other home:

- "Each rule is stated once": project-os-dev REQ-0027, and in the template `docs-audit/SKILL.md`, which counts a rule stated in full in two files as drift.
- "Bases views are for people": `SNAPSHOT.md`. "Statuses" section: close-out step 1. The threshold for asking: preflight step 1.
- The inbox's reason: added to `inbox-triage/SKILL.md`. "The negative result is part of the scan": was missing from `risk-scan/SKILL.md`, added as step 4.
- The list "bugfix, feature, refactor, behaviour change" went with the merged preflight line, as the table above has it. It was the definition of "work"; in the template it now appears only in the `planner` agent's description.

Also changed, beyond the list: `TEST-RUNS.md`, "Long commands", now says a main session is not held to the four-minute checks, so it agrees with the rule. The first paragraph of `ESTIMATES.md` says "a long job" like its first rule. `ADAPTER.md` no longer says "Do a small change yourself"; its table still sends small changes to the main loop.
