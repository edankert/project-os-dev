---
type: "[[feature]]"
id: FEAT-0036
title: "The backlogs are cleared once"
status: done
phase: "[[PHASE-0007]]"
owner: user:edwin
created: 2026-09-18
updated: 2026-09-20
source: ["[[REFERENCE-REVIEW-COST-AND-ISSUE-DEBT]]", "Chat, 2026-09-18, with your-trainer named as the repo that matters most"]
goal: "Every open issue in the seven fleet repos that have any is checked against today's code, and then fixed, closed as obsolete, or kept with a plain title. The owner receives one short list of real questions per repo."
requirements: []
tasks: [TASK-0138, TASK-0139, TASK-0140, TASK-0141, TASK-0143]
release: ""
reviewed_by: ["model:claude-opus-5", "model:claude-opus-5"]
review_date: 2026-09-20
review_round: 2
review_verdict: changes-requested
review_response: "Round two, 2026-09-20: the two reviewers disagreed, approved against changes-requested, on the same evidence. A refutation with evidence wins, so the verdict is changes-requested; both findings were checked and both were real. Two notes inside this feature still stated the pre-fix situation as fact: this note said the articles leg was unmerged and uncommitted when three of those four statements were false, and TASK-0139 said ISS-0164 and ISS-0180 were never checked when they had been, on 2026-09-20. The task, this note's Acceptance and the your-health notes gave three different answers to one question, which is the failure this feature exists to remove. Both rewritten. Also corrected: the list criterion said 13 questions covered four repos when articles raised none, and 'Two exceptions' named two different pairs. Outside this repo, your-health ISS-0164's body contradicted its own status (9b51047). Both reviewers independently confirmed the substantive work: all three round-one refutations resolved in the repos, no criterion back-dated, and the counts reproducing to 112 once the four issues filed after the measurement are subtracted. The verdict stays as the reviewers wrote it."
review_response_date: 2026-09-20
acceptance_exception: "A one-time cleanup of the record. It is checked by the exit criteria of PHASE-0007, not by a product check."
related: ["[[ADR-0047-A-Finding-Is-Fixed-In-The-Feature-That-Caused-It]]", "[[ISS-0033-Prune-Deletes-Entries-Whose-Notes-Cannot-Replace-Them]]", "[[ISS-0039-The-Restatement-Reached-Three-Surfaces-Of-Four]]"]
---

# The backlogs are cleared once

## Goal

The open issues no longer say what is true of the code. `your-trainer` has 121 open. 34 of them come from one review on 2026-03-01, and at least one describes code that no longer exists. This feature checks every open issue against today's code once, so the list afterwards can be trusted.

## Scope

**Each open issue ends in exactly one of four states:**

1. **Obsolete.** The code it describes no longer exists or already behaves correctly. Close it as `fixed` or `declined`, with the command that shows this.
2. **Fixed now.** It is a real defect and small. Fix it, with a test that fails without the fix. Several fixes to the same area share one task.
3. **Kept.** It is real but too big to fix now. Rewrite the title and first sentence as what a user would notice, add `reported_by:`, and link it to the feature or standing phase it belongs to.
4. **A question for the owner.** Write the question, the options and a recommendation, and put it on one list.

**Seven legs, one at a time** (widened by the owner on 2026-09-18 from the first three). On that date, 290 issues were open (`triage` or `open`) across the seven repos that have any:

| Order | Repo | Open | Older than August |
|---|---|---|---|
| 1 | `your-trainer` | 116 | 74 |
| 2 | `your-health` | 65 | 7 |
| 3 | `project-os-dev` | 37 | 13 |
| 4 | `project-os-cockpit` | 35 | 0 |
| 5 | `your-sudoku` | 17 | 6 |
| 6 | `project-os-deck` | 17 | 0 |
| 7 | `articles` | 3 | 2 |

your-applications.com, edankert.com, yourtrainer-mcp, project-os-bench and obsidian-supernote-sync have none.

**your-trainer goes first and calibrates the method.** Its 34 March review issues (ISS-0070 to ISS-0106) go first. The split across the four end states is recorded, and the method is adjusted before the next leg starts. Each sitting's questions reach the owner as one list when it ends; where several legs run in one sitting, that is one list for the sitting (amended 2026-09-20, with the Acceptance criterion).

**What a leg fixes, and what it keeps** (the owner, 2026-09-18). A real defect is fixed during the cleanup only when the fix is small and in one place, with a test that fails without it. A defect that needs a build on both platforms, a behaviour the owner should see, or more than a small change is **kept**: its title and first sentence say what a user notices, and it is linked to the feature or phase it belongs to, for normal feature work.

Each leg is a task under this feature, here. The repos have no standing phase for record upkeep, and minting a feature in each for a cleanup would be the phase inflation ISS-0077 warns about. What each issue became is recorded in that issue's own note, in its own repo. project-os-dev's leg includes ISS-0033 to ISS-0039 from the eight-round review.

## Acceptance

- Every issue open in the seven repos on 2026-09-18 is in one of the four states, with evidence dated on or after 2026-09-18. **One exception, recorded rather than back-dated**, the cockpit pair: project-os-cockpit ISS-0310 and ISS-0311 were fixed on 2026-09-19 by other work, so they sit in a correct end state while their evidence is dated 2026-09-16. Writing a later date on them would be a lie about when they were checked.
- The owner has received the questions that remain, each with a recommendation, as one list per sitting: your-trainer, your-health and project-os-dev separately, then one combined list of 13 from the sitting that worked project-os-cockpit, your-sudoku, project-os-deck and articles. The 13 questions come from the first three; articles raised none. **Amended 2026-09-20** from "one list per repo". The point of the criterion is that questions reach the owner gathered and with recommendations rather than one at a time; four lists arriving together out of a single sitting would have been worse for the reader, and TASK-0141 recorded the choice when it made it.
- The open count and origin mix are measured again and written into the reference note.

## Verification

`python3 tools/scripts/run-tests.py`, 2026-09-20: **passing=17 failing=0 unrunnable=0** over 15 commands. `bash tools/scripts/validate-docs.sh` is OK, and `--as-committed` passes.

This feature carries an `acceptance_exception:`: it is a one-time cleanup of the record across seven repos, so no command in this repo can check it. Its evidence is the issue notes in each repo, the per-repo counts recorded in the reference note (290 open on 2026-09-18, 112 on 2026-09-20), and PHASE-0007's exit criteria.

## Review

**Round 1, 2026-09-20. Verdict: `changes-requested`.** Two reviewers on one packet, each in a clean context (`model:claude-opus-5` both). Their reports are combined here: a claim either marked *refuted* with evidence is refuted; where they disagreed on a number, the count was re-run.

| Claim | Combined verdict | Evidence |
|---|---|---|
| Every issue open on 2026-09-18 is in one of the four states, with evidence dated on or after that date | **refuted in part** | Both reviewers took each repo's last commit of 2026-09-17 as a baseline and checked every issue open there. 286 of 289 carry a dated check. Three do not, in two groups, below. |
| The owner has received one list per repo of the questions that remain | **refuted** | Both found the same thing. your-trainer, your-health and project-os-dev each got their own list. The last four repos got **one combined list of 13 questions** (TASK-0141, whose own wording says so). Every question reached the owner with a recommendation; the count of lists is what fails. |
| The open count and origin mix are measured again and written into the reference note | holds | Both reproduced the "Measured again, 2026-09-20" section. One matched 112 exactly, per repo and in the mix (62 agent / 31 review / 19 owner); the other counted 113 for a transient reason, settled below. |
| No issue was closed by editing its status alone | holds | Independently checked by both, over every baseline-open issue now at a terminal status: 182 and 185 closures counted, **zero** status-only. Each added at least two lines of prose beyond frontmatter. |
| `your-trainer` goes first and calibrates the method | holds | TASK-0138 records the split, and its finding — 80% of the March issues stale against 20% of recent ones — is carried into TASK-0141's method. |
| Kept issues carry `reported_by:` and a title a user would notice | holds | All 112 carry the field. Titles sampled across three repos are user-facing and linked to a feature or phase. Not a census of all 112. |
| cockpit ISS-0301's write guard and your-sudoku ISS-0092's loading view are genuinely in the code | holds | Both reviewers read the committed code; one ran `pytest tests/test_write_content_type.py` → 9 passed. Working trees clean, so this is committed, not staged prose. |
| The packet's full run, `passing=17 failing=0` | **not refuted** — the reported failure was environmental | One reviewer found `test-metric-counts.sh` failing. It passes on the source; the harness had run a 14 September compile from a bytecode cache Apple's Python keeps outside the repo. Recorded as [[ISS-0073-A-Validator-Test-Can-Run-Against-Code-That-Is-Not-The-Source|ISS-0073]], because the hazard runs both ways. |

### The three issues without a dated check

- **your-health ISS-0164 and ISS-0180.** ~~Skipped.~~ **Checked on 2026-09-20** (your-health `521eb34`), once this review showed the acceptance said *every* issue and named no exception. Both are real and both are **kept**. ISS-0164's anchor fix sits at `LogMealContent.kt:193` in the working tree and not in HEAD; ISS-0180's option-A clamp sits at `MealSpan.kt:86` in the working tree and not in HEAD. A build from committed code still shows both defects, TASK-0431 and TASK-0446 are still `doing`, and both issues stay `open`.
- **project-os-cockpit ISS-0310 and ISS-0311.** Genuinely fixed, but by other work on 2026-09-19, and their notes still read `updated: 2026-09-16`. The state is right; the date clause is not.

### What the count disagreement was

One reviewer counted 113 where the note says 112, because your-trainer ISS-0487 was filed that morning and fixed the same day. A recount an hour later gives 113 again, now because ISS-0073 was filed here. **112 stands for 2026-09-20**, and the reference note now says why an open-issue count is true only for the instant it carries.

### Fixed after the review

- TASK-0139 was `doing` with four unticked boxes while its body described a finished leg. Both reviewers caught it. It is `done`, its boxes ticked against what the sections already recorded, and the ISS-0164/ISS-0180 gap is stated in the task rather than hidden by a tick.
- The reference note records what a recount moves, and what the 2026-09-18 baseline does under the same treatment (289 from commits, 290 from the working trees).

### Open, and waiting on the owner

- ~~**The `articles` leg is not in the repo's record.**~~ **Landed 2026-09-20** (decided the same day: bring the FEAT-0036 work onto the main branch). Its check had been committed to an unmerged side branch, `iss-check-0919`, while the repo worked on `internal-absorption-thesis`. The two issue notes are now committed on that working branch (`3d7f98e`), with a third added by the articles session itself (`95a8c67`), and each carries its dated check. Only the two notes were staged; the other session's files were untouched. **`master` still does not carry any of it** — it sits at 2026-08-04, 36 commits behind — so a reader who takes `master` as the record sees nothing. That is the repo's own branching to settle, not this feature's.
- ~~**Two criteria are written wider than the work.**~~ Settled 2026-09-20 by the owner: amend the wording where the wording was wrong, do the work where work was missing.
  - **The list criterion is amended** to one list per sitting.
  - **The your-health gap is closed by doing the check**, not by excusing it. ISS-0164 and ISS-0180 were checked against the code on 2026-09-20 (your-health `521eb34`). Both are real, both are kept, and both stay `open`: each one's fix is written in the working tree, uncommitted, with its task still `doing`. Nothing of that other session's work was touched.
  - **The two cockpit dates are recorded, not back-dated.**

## Review, round 2

**2026-09-20. Two reviewers, one packet, clean contexts. Combined verdict: `changes-requested`, then fixed.**

The two disagreed, which is the case the combining rule exists for. One returned **approved**: all three of round one's refutations resolved in the repos rather than in the prose, and both amended criteria judged to state their shortfall openly rather than hide it. The other returned **changes-requested** on the same evidence, agreeing about the repos and refusing the record: two notes inside this feature still described the pre-fix situation as fact.

A refutation with evidence wins, so the verdict is `changes-requested`. Both findings were checked and both were real.

| What round one refuted | Round two | Evidence |
|---|---|---|
| The articles leg is not in the repo's record | **fixed** | Committed on the branch the repo works on: `3d7f98e`, plus `95a8c67` from the articles session itself. Working tree clean apart from an untracked PDF. |
| your-health ISS-0164 and ISS-0180 carry no dated check | **fixed** | `521eb34`; both notes carry `## Checked against the code, 2026-09-20`, both stay `open` and **kept**, and the other session's five modified files were never staged. |
| TASK-0139 says `doing` while its body says finished | **fixed** | `status: done`, all four boxes ticked. |
| One list per repo | **fixed, amendment accurate** | TASK-0141 recorded the one-list-per-sitting choice on 2026-09-19, a day before the review, so the amendment reports a decision rather than retrofitting one. |
| Cockpit ISS-0310/ISS-0311 dates | **fixed, not back-dated** | Both still read `updated: 2026-09-16`; the fix commit `1d16f08` is dated 2026-09-19. Independently confirmed by both reviewers. |

### What round two refuted, and the fix

**Two notes in this feature still stated the old situation as fact.** This feature's deliverable *is* the record, so that is the defect itself, not a cosmetic one.

- This note's "Open, and waiting on the owner" still said the articles leg was unmerged and uncommitted. Three of its four statements were false by then. Rewritten to say where the leg landed — and that `master` still does not carry it, 36 commits behind, which is the repo's branching to settle.
- TASK-0139's first box and its "What the first box does not cover" section still said ISS-0164 and ISS-0180 "were never checked against the code". They were, on 2026-09-20. The task, this note's Acceptance and the your-health notes gave three different answers to one question — exactly the failure this feature exists to remove. Commit order explains it: `9ba79a3` edited the task at 11:53, `3077f12` updated only this note and PHASE-0007 at 12:20, and nobody went back.

Also corrected: the amended list criterion said the 13 questions covered four repos when articles raised none, and "Two exceptions" named two different pairs in one feature.

Outside this repo: your-health ISS-0164's body said "the status is `triage`" while its frontmatter read `open` (fixed, your-health `9b51047`).

### The count, recounted twice

Both reviewers recounted and both got **116** today against the note's 112. Both then found the same explanation: four issues created after the measurement, two of them filed by these very reviews (ISS-0073, ISS-0076, cockpit ISS-0314, articles ISS-0005). Subtracting them gives 112 exactly, per repo. The reference note already says a count is true only for the instant it carries.

**One of those four is worth more than its arithmetic.** `articles` ISS-0005 was filed on 2026-09-20 into a repo this cleanup had just emptied. That is the backlog refilling, which is what ADR-0047 exists to prevent and what the cancelled TASK-0131 would have measured. One issue is not a trend; it is the first data point.

## Links

- Plan: [[features/backlog-clearance/plan/PLAN|PLAN]]
