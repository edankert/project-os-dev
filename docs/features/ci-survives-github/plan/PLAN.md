---
type: "[[plan]]"
title: "Delivery plan: CI goes red only for a real failure"
status: active
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
implements: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
related: ["[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]", "[[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]", "[[ADR-0025]]", "[[RISK-0010-A-Second-Run-Can-Hide-A-Real-Intermittent-Defect]]"]
---

<!-- Plans deliberately carry no `id:` / `aliases:`; see docs/__templates__/plan.md. -->
# Delivery plan: CI goes red only for a real failure

After this plan, a red validate-docs run on GitHub names the job that failed, docs or tests, and a test that fails once and then passes is reported as flaky instead of failing the run. The pre-push hook catches a commit that differs from the working tree before it leaves. The weekly link check stops failing for sites that refuse robots. All code lands in the template, `~/Dev/repos/project-os`, and reaches the other repos by the template sync.

## Where the code goes

All paths are in the template.

- `.github/workflows/link-check.yml`: TASK-0225.
- `tools/scripts/hooks/pre-push`, `tools/instructions/HOOKS.md`, `tools/scripts/test-prepush.sh`: TASK-0226.
- `tools/scripts/run-tests.py`, `tools/instructions/TEST-RUNS.md`, `tools/scripts/test-run-progress.sh` or a new test script: TASK-0227.
- `.github/workflows/validate-docs.yml`: TASK-0228.
- `tools/instructions/TESTING.md`, and `tools/skills/test-authoring/SKILL.md` if it restates the rules: TASK-0229.
- `tools/scripts/test-verdict-model.sh`, `tools/scripts/test-ledger-checks.sh`: TASK-0230.
- `tools/scripts/validate-docs.py`, `tools/instructions/STATUSES.md`, `DECISIONS.md`, `HOOKS.md`, `LIFECYCLE.md`, and the release-prep and release-verification skills: TASK-0231.
- The citation check in `tools/scripts/validate-docs.py`: TASK-0232.
- `.github/workflows/validate-docs.yml` and `tools/adapters/claude-code/plugin/.claude-plugin/plugin.json`: TASK-0233.

## Delivery sequence

1. [[TASK-0225-The-Weekly-Link-Check-Fails-Only-On-A-Dead-Link-In-A-Living-Document|TASK-0225]]: the link check. It touches nothing else, so it goes first.
2. [[TASK-0228-The-Validate-Docs-Workflow-Reports-Docs-And-Tests-As-Two-Jobs|TASK-0228]]: the two jobs. No dependency on the others, and it changes no rule.
3. [[TASK-0229-TESTING-Says-What-A-Test-Needs-To-Pass-On-GitHubs-Runner|TASK-0229]]: the rules in TESTING.md. Prose only.
4. [[TASK-0226-The-Pre-Push-Hook-Refuses-A-Commit-That-Fails-The-Docs-Checks|TASK-0226]]: the docs check in the pre-push hook. The change to REQ-0040 was decided on 2026-12-19 (amendment in the REQ), so it was built.
5. [[TASK-0227-CI-Runs-A-Failing-Test-Twice-And-Names-A-Flaky-One|TASK-0227]]: the retry in CI. The changes to REQ-0040 and ADR-0025 were decided on 2026-12-19 (amendments in both), so it was built.
6. [[TASK-0230-Two-Template-Test-Scripts-Fail-Since-Their-Cutover-Dates-Passed|TASK-0230]]: two template test scripts that failed because rule dates had passed. Found while running every template test; done.
7. [[TASK-0231-A-Rule-Past-Its-Date-Is-An-Error-Only-At-A-Release|TASK-0231]]: a rule past its date warns at a commit and push and is an error only in `validate-docs.sh --release`. Required since 2026-12-19; done.
8. [[TASK-0232-The-Citation-Check-Accepts-A-Persons-Own-Settings-File|TASK-0232]]: the citation check accepts `.claude/settings.local.json`. Found by the template's first CI run since October; done.
9. [[TASK-0233-CI-Tests-The-Plugin-On-The-Claude-Code-Version-It-Was-Changed-For|TASK-0233]]: CI tests the plugin on Claude Code 2.1.330. Found by the same run; done.
10. [[TASK-0234-After-A-Rules-Date-An-Old-Finding-Warns-And-A-New-One-Is-An-Error|TASK-0234]]: after a rule's date an old finding warns and a new finding is an error, as intended; narrows TASK-0231. Done.

11. [[TASK-0235-A-Changed-Picture-Under-Docs-No-Longer-Stops-The-Validator|TASK-0235]]: a changed picture under `docs/` no longer stops the validator. Done.
12. [[TASK-0236-A-Manual-Test-That-Went-Stale-Warns-Outside-The-Release-Check|TASK-0236]]: a manual test that went stale warns outside the release check. Done.
13. [[TASK-0237-The-Project-Line-Counts-Review-Stale-Only-When-It-Is-An-Error|TASK-0237]]: the project line counts review-stale only when it is an error. Done.

TASK-0230 to TASK-0237 are done and link no test; their evidence is the template's test scripts and the green run 50500977178, named in each task's Result section. TASK-0225 to TASK-0229 stay `doing` until the owner walks TST-0053 and the independent review is run.

Then the change note, the template synced into this repo and the other repos, and a check that each repo's next validate-docs run shows two jobs.

## Dependencies

- **Hard (met 2026-12-19):** TASK-0226 and TASK-0227 needed the owner's decision on REQ-0040, and TASK-0227 on ADR-0025.
- **Soft:** TASK-0227's warning annotation is easier to see once TASK-0228 has split the jobs, because it then sits on the "tests" job.

## Open questions

The feature note lists them, under "Open questions"; all three were decided on 2026-12-19.
