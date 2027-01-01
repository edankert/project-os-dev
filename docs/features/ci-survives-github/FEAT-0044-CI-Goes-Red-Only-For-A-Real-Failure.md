---
type: "[[feature]]"
id: FEAT-0044
aliases: ["FEAT-0044"]
title: "CI goes red only for a real failure, and a red run says whether the docs or the tests failed"
status: doing
phase: ""
owner: user:edwin
created: 2026-12-19
updated: "2026-12-29"
source: ["Chat, 2026-12-19, on validate-docs runs that fail on GitHub in many repos"]
goal: "In every project-os repo, a red validate-docs run means the pushed code or its notes are broken, and the run says which of the two failed. A test that fails once and passes on a second try is named as flaky instead of turning the run red. The weekly link check fails only on a dead link in a document that is still in use."
requirements: []
tasks: ["[[TASK-0225]]", "[[TASK-0226]]", "[[TASK-0227]]", "[[TASK-0228]]", "[[TASK-0229]]", "[[TASK-0230]]", "[[TASK-0231]]", "[[TASK-0232]]", "[[TASK-0233]]", "[[TASK-0234]]", "[[TASK-0235]]", "[[TASK-0236]]", "[[TASK-0237]]"]
release: ""
acceptance_exception: ""
acceptance: "[[TST-0053-A-Push-Gets-A-Docs-Verdict-And-A-Tests-Verdict-And-A-Flaky-Test-Is-Named]]"
design: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related:
  - "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
  - "[[FEAT-0043-A-Push-Waits-Minutes-Not-Hours]]"
  - "[[ADR-0025]]"
  - "[[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]"
  - "[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]"
  - "[[RISK-0010-A-Second-Run-Can-Hide-A-Real-Intermittent-Defect]]"
---

# CI goes red only for a real failure, and a red run says whether the docs or the tests failed

## Goal

When the validate-docs workflow on GitHub turns red, the person reading it should know at once whether the notes or the product tests failed, and should be able to trust that something is really broken. Today almost every red run is a product test, often one that passes on the next run, and it is reported under the name "validate-docs". The weekly link check is red in ten repos for sites nobody can fix.

## As reported

> [!note] Reported — 2026-12-19
> The validate-docs runs go red again and again across the repos. Required: either simpler rules, or tests that are right and sturdy enough for GitHub's runner.

The documentation rules are not the problem, so this feature does not simplify them. It makes the tests and the workflows survive GitHub's runner.

## Why

The owner read every failed CI run across 16 GitHub repos, from 2026-07 to 2026-12-19:

- About 60 runs of the validate-docs workflow failed. Only 4 of them failed a documentation rule. One was an ITEM-STATUS mismatch (supernote-tone-fill 06ede3c: the snapshot said doing, the note said backlog). Three were "sync-snapshot would update 1 field" (project-os-deck 26e7dcd and eb3b7ed, supernote-perspective-guides 48cb82d).
- All four of those were a commit that differed from the working tree. `validate-docs.sh --as-committed` finds that in seconds. Only LIFECYCLE.md close-out step 8 asks for it, and the pre-push hook (`tools/scripts/hooks/pre-push`) runs only `run-tests.py --pre-push`.
- Every other failure was the step "Run the declared suite". That step runs the repo's product tests inside the one job named validate-docs. So a failing Jest or Gradle test shows as "validate-docs failed". It also stops the later steps (`sync-snapshot.py --check`, `generate-adapters.py --check`) from running, so the docs get no verdict at all.
- About 10 of the test failures passed on the next run with no change to the code under test. project-os-deck: "test timed out after 30000ms" (662a3be, 158e489). your-health: MealSectionHoursStoreTest (4da78c1) and LogMealViewModelTest (cd62124). project-os-cockpit: "I/O operation on closed file" (fc94613). supernote-perspective-guides: TST-0004 and TST-0005 failed in turn on 2026-12-17 and 2026-12-19, until fixed waits of 760 ms were replaced.
- Other failures came from tests that only work on the author's Mac. supernote-tone-fill compared an exact fingerprint of floating-point drawing output, which differs on the Linux runner (5bea8ef: "139:292b8016" against "139:6fd30665"). project-os-cockpit tests read `/home/runner/Dev/repos/project-os`, a sibling checkout that does not exist on the runner. `gradlew` was committed without its executable bit in your-sudoku, your-health and your-trainer. your-sudoku TST-0072 ran `./.venv/bin/python`.
- The weekly link-check workflow (`.github/workflows/link-check.yml`, lychee with `fail: true`) is red in 10 repos, in some for 12 weeks running: your-health since 2026-09-28, project-os-dev since 2026-10-05. The errors are sites that refuse robots (403 from substack, medium, sciencedirect, zendesk help centres and epicgames; 405 from proko and domo; 406 from radiopaedia) and pages that have gone from dated research notes under `docs/reference/`. Nobody can fix these in the repo, and session start repeats "CI: link-check failed" in every session. your-health already carries its own `--accept 200..=299,403,429`.

## Scope

All of it is built in the template, `~/Dev/repos/project-os`, and reaches the other repos by the template sync.

1. [[TASK-0225-The-Weekly-Link-Check-Fails-Only-On-A-Dead-Link-In-A-Living-Document|TASK-0225]]: the weekly link check counts a site's refusal of robots (403, 405, 406, 429) as reachable, and does not read `docs/reference/` or `docs/archive/`.
2. [[TASK-0226-The-Pre-Push-Hook-Refuses-A-Commit-That-Fails-The-Docs-Checks|TASK-0226]]: the pre-push hook runs `validate-docs.sh --as-committed` before the tests, and refuses the push when the commit fails checks the working tree passes.
3. [[TASK-0227-CI-Runs-A-Failing-Test-Twice-And-Names-A-Flaky-One|TASK-0227]]: in CI, `run-tests.py` runs a failing command a second time. A command that passes the second time counts as passing and is named as flaky at the end of the run and in a GitHub warning annotation. `PROJECT_OS_CI_RETRIES=0` turns this off. Local and pre-push runs do not retry.
4. [[TASK-0228-The-Validate-Docs-Workflow-Reports-Docs-And-Tests-As-Two-Jobs|TASK-0228]]: the validate-docs workflow has two jobs, "docs" and "tests", so each push gets both verdicts and a red run names the job that failed.
5. [[TASK-0229-TESTING-Says-What-A-Test-Needs-To-Pass-On-GitHubs-Runner|TASK-0229]]: TESTING.md, "Automated tests — executed by CI", states what a test must do to pass on GitHub's runner.
6. [[TASK-0230-Two-Template-Test-Scripts-Fail-Since-Their-Cutover-Dates-Passed|TASK-0230]]: two template test scripts failed because their rules' dates had passed; fixed.
7. [[TASK-0231-A-Rule-Past-Its-Date-Is-An-Error-Only-At-A-Release|TASK-0231]]: a rule past its date warns at a commit and push and is an error only in `validate-docs.sh --release`.
8. [[TASK-0232-The-Citation-Check-Accepts-A-Persons-Own-Settings-File|TASK-0232]]: the citation check accepts `.claude/settings.local.json`.
9. [[TASK-0233-CI-Tests-The-Plugin-On-The-Claude-Code-Version-It-Was-Changed-For|TASK-0233]]: CI tests the plugin on Claude Code 2.1.330.

10. [[TASK-0234-After-A-Rules-Date-An-Old-Finding-Warns-And-A-New-One-Is-An-Error|TASK-0234]]: after a rule's date an old finding warns and a new finding is an error; narrows TASK-0231.
11. [[TASK-0235-A-Changed-Picture-Under-Docs-No-Longer-Stops-The-Validator|TASK-0235]]: a changed picture under `docs/` no longer stops the validator.
12. [[TASK-0236-A-Manual-Test-That-Went-Stale-Warns-Outside-The-Release-Check|TASK-0236]]: a manual test that went stale warns outside the release check.
13. [[TASK-0237-The-Project-Line-Counts-Review-Stale-Only-When-It-Is-An-Error|TASK-0237]]: the project line counts review-stale only when it is an error.

TASK-0230 to TASK-0237 were found while building the first five and were fixed under QUALITY.md's rule for a defect found elsewhere.

Out of scope:

- Fixing individual product tests in other repos. Each repo fixes its own under its own task. supernote-perspective-guides is red today, and another session is working on it under that repo's TASK-0107.
- Changing or simplifying the documentation rules. Four failures in six months were documentation rules, and all four were caught by an existing check run at the wrong moment; TASK-0226 moves that check.
- Committing `gradlew` with its executable bit in the repos that lack it. That is a one-line fix in each repo. TASK-0229 states the rule.

## Acceptance

1. A link-check run over a note that links to a site answering 403, 405, 406 or 429 passes. A link under `docs/reference/` or `docs/archive/` is not checked. A link answering 404 in any other note fails the run.
2. With a commit whose `SNAPSHOT.yaml` differs from the working tree in a way `sync-snapshot.py --check` reports, `git push` is refused by the pre-push hook before any test runs, and the hook names the failing check. A commit that passes `--as-committed` goes on to the tests as before.
3. In a run with `CI` set, a command that fails once and then passes counts as passing; the run's last lines name it as flaky, and the log carries a `::warning` line naming it. A command that fails twice counts as failing. With `PROJECT_OS_CI_RETRIES=0`, or without `CI`, a failing command runs once.
4. A push whose product test fails shows the validate-docs run with the "docs" job green and the "tests" job red. `sync-snapshot.py --check` and `generate-adapters.py --check` ran in that push.
5. TESTING.md, "Automated tests — executed by CI", lists the three rules of TASK-0229, each with one of the failures from the Why section as its example.

## Verification

Built in the template, project-os commits a2092db, ce7531a, 9910f10, d99a28a, e39f0de, 19efa3e, 9745644 and 9119609. The template's test scripts pass, and GitHub run https://github.com/edankert/project-os/actions/runs/50500977178 is green in both jobs. Not yet checked on GitHub: a flaky test named on a run's page, and a run with `docs` green and `tests` red. Both are steps of the TST-0053 acceptance walk, which the owner has not done. TASK-0225 to TASK-0229 and this feature stay `doing` until that walk and the independent review.

## Open questions

These came from the impact analysis. All three were decided on 2026-12-19, as recommended: option 1 in each. The amendments are at the end of REQ-0040 and ADR-0025.

1. **REQ-0040 forbids what TASK-0226 builds.** REQ-0040 says the pre-push hook "SHALL refuse a push only when a command it ran ended `failing`". TASK-0226 adds a second reason to refuse: the commit fails the docs checks. Options: amend REQ-0040's statement to allow a docs refusal (recommended, since the docs check takes seconds and only finds real faults), or keep REQ-0040 and make the docs check a warning that lets the push go.
2. **REQ-0040 forbids what TASK-0227 builds.** REQ-0040 says "Runs other than the pre-push run SHALL behave as before, apart from exit 75". A CI run that retries a failing command does not behave as before. FEAT-0043's scope also lists "any change in CI's behaviour" as out of scope, though that feature's tasks are done. Options: amend REQ-0040 to add the retry as a second exception (recommended), or write a new requirement for CI runs and narrow REQ-0040 to the pre-push run.
3. **ADR-0025 says the CI run is the verdict. Is a run that passes on the second try still that verdict?** The ADR does not mention retries, so there is no direct contradiction. But its reasoning is that "a red automated test is a broken build", and with a retry an intermittently red test gives a green build. Options: add a consequence to ADR-0025 saying a pass on the second run is a pass and is named as flaky (recommended), or write a new ADR for the retry.

## Assumptions

These are the readings the request most directly supports. Each can be disputed before the task is built.

- TASK-0227 retries only a command that ended `failing`. It does not retry `unrunnable` (exit 75, 127, a missing tool) or `timed_out`, because a second run of those costs the full timeout and rarely changes the answer.
- In a repo that declares `ci.suite_command`, the command retried is the whole suite, and the name reported as flaky is the suite command or the test note's ID. `run-tests.py` does not see the names of single test cases inside a Gradle or Jest run.
- TASK-0226 checks the commit at `HEAD`, which is what `validate-docs.sh --as-committed` checks. `PROJECT_OS_SKIP_PREPUSH=1` skips only the tests, as its message says today; `--no-verify` skips both.
- No new requirement note. The five tasks carry their own Definition of Done, and the acceptance check covers the feature. If the owner chooses option 2 under question 2, a requirement note follows.

## Links

- Plan: `plan/PLAN.md`
- Risk: [[RISK-0010-A-Second-Run-Can-Hide-A-Real-Intermittent-Defect]]
- Acceptance: [[TST-0053-A-Push-Gets-A-Docs-Verdict-And-A-Tests-Verdict-And-A-Flaky-Test-Is-Named]]
- Requirements this feature changes: [[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]], [[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]
- Template paths: `.github/workflows/validate-docs.yml`, `.github/workflows/link-check.yml`, `tools/scripts/hooks/pre-push`, `tools/scripts/run-tests.py`, `tools/instructions/TESTING.md`, `tools/instructions/TEST-RUNS.md`

## Decision record

> [!note] Answered in the bar, asked by agent:claude — 2026-12-29 (user:edwin)
> Is the estimate of when the owner is needed again filed as a feature, with a first version in the project-os template? Decided: yes, it is filed and built ([[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]). The agent gives a time range and keeps it current, the line above the prompt shows it, and actual times are recorded from the start. The cockpit list and learning from the history come later.
