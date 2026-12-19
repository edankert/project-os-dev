---
type: "[[change]]"
id: CHG-20261219-CI-Goes-Red-Only-For-A-Real-Failure
title: "A rule past its date no longer refuses a commit, CI reports docs and tests as two jobs and runs a failing test twice, and the pre-push hook checks the commit's docs"
status: merged
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
commit: "project-os a2092db, ce7531a, 9910f10, d99a28a, e39f0de, 19efa3e, 9745644, 9119609, e4ad1d8"
pr: ""
impacts: ["tools/scripts/validate-docs.py", "tools/scripts/grandfather.py", "tools/scripts/hooks/pre-commit", "tools/scripts/test-old-findings.sh", "tools/GRANDFATHERED.yaml", "tools/scripts/run-tests.py", "tools/scripts/hooks/pre-push", ".github/workflows/validate-docs.yml", ".github/workflows/link-check.yml", "tools/sync/MANIFEST.yaml", "tools/instructions/STATUSES.md", "tools/instructions/DECISIONS.md", "tools/instructions/HOOKS.md", "tools/instructions/LIFECYCLE.md", "tools/instructions/TESTING.md", "tools/instructions/TEST-RUNS.md", "tools/skills/release-prep/SKILL.md", "tools/skills/release-verification/SKILL.md", "tools/skills/test-authoring/SKILL.md", "tools/adapters/claude-code/plugin/.claude-plugin/plugin.json"]
platforms: []
issues: []
features: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
reviewed_by: ""
review_date: ""
review_verdict: ""
related: ["[[REQ-0040-A-Push-Is-Held-Only-By-A-Real-Failure-And-Only-For-A-Set-Time]]", "[[ADR-0011-No-Permanent-Warning-Tier]]", "[[ADR-0025-An-Executable-Test-Records-No-Verdict]]", "[[RISK-0010-A-Second-Run-Can-Hide-A-Real-Intermittent-Defect]]"]
---

# CI goes red only for a real failure

## Summary

After its next template sync, a project-os repo is no longer refused a commit because a date passed, and a red run on GitHub says whether the notes or the tests failed. Edwin asked for this on 2026-12-19: "The validate-docs keep failing in all the different repos".

What was wrong, counted on 2026-12-19:

- `validate-docs.sh` failed on the working tree in 11 of 27 repos. In ten of them nobody had changed anything: nine validator rules had reached their dates on 2026-12-17, and waivers had expired.
- Of about 60 red `validate-docs` runs on GitHub since July, 4 were a docs rule. The rest were a product test, reported under the same job name.
- The weekly link check was red in 10 repos, in some for 12 weeks in a row.

What changed for someone using a synced repo:

- **A date alone refuses nothing, and a new finding is still an error.** After a rule's promotion date, a finding the repo already had warns at a commit, at a push and in CI, and is an error only in `bash tools/scripts/validate-docs.sh --release`, which the release-prep and release-verification skills run. A finding that appears later is an error everywhere. A waiver past its `waiver_expires:` warns outside `--release`. Edwin: "I was only considering the old findings, new findings need to be addressed" ([[ADR-0011-No-Permanent-Warning-Tier|ADR-0011]], amended twice; [[TASK-0234-After-A-Rules-Date-An-Old-Finding-Warns-And-A-New-One-Is-An-Error|TASK-0234]]).
- **The old findings are listed in `tools/GRANDFATHERED.yaml`, section `old:`.** The pre-commit hook runs `grandfather.py --old` and stages the file, so the first commit after the sync records them. Until then a rule past its date warns for every finding.
- **The `validate-docs` workflow has two jobs**, `docs` and `tests`. A failing Jest or Gradle test now reads "tests failed", and the snapshot and adapter checks run even when a test fails. The `tests` job also sets up Node when the repo has a `package-lock.json`.
- **CI runs a failing test command a second time.** If it passes then, the run is green, and the test is named as flaky at the end of the log and in a warning on the run's page. `PROJECT_OS_CI_RETRIES=0` turns this off. A local run and a pre-push run never run a command twice ([[RISK-0010-A-Second-Run-Can-Hide-A-Real-Intermittent-Defect|RISK-0010]]).
- **The pre-push hook checks the commit's docs first.** It runs `validate-docs.sh --as-committed` and refuses the push when that fails. All four docs failures on GitHub were a commit that differed from the working tree. `PROJECT_OS_SKIP_PREPUSH=1` skips the tests and not this check; `--no-verify` skips both.
- **The weekly link check accepts a site that refuses a robot** (403, 405, 406, 429) and does not read `docs/reference/` or `docs/archive/`. A page that is gone (404, 410) still fails it.
- **TESTING.md says what a test needs to pass on GitHub's runner**: wait for the event and not a fixed time, do not compare exact floating-point output across machines, read nothing outside the commit.

## Impact

- **`.github/workflows/link-check.yml` is now template-owned.** A sync overwrites it. A repo that edited its copy (your-health and project-os-deck wrote their own `--accept` lists) is told so by the sync and should take the template's copy; those local lists are no longer needed. A link only one repo needs skipped goes in `.lycheeignore` at the repo root.
- **A repo that keeps its own `validate-docs.yml`** (project-os-dev, your-trainer) merges the two-job form by hand. project-os-dev's is done. The eight Supernote repos edited theirs only to add the Node step, which the template now has, so they can take the template's copy.
- **The findings are still there.** The 10 repos that failed for dates now pass with warnings, because their old findings are listed at the first commit after the sync. Their release check will fail until the findings are cleared or exempted. A finding that appears after the list is written is an error at a commit.
- The template's CI now tests the Claude Code plugin on 2.1.330 (TASK-0233), and the citation check accepts `.claude/settings.local.json` (TASK-0232). Both were found by the template's first CI run since October.

## Verification

- Template test scripts, all passing on 2026-12-19, locally and on GitHub: `test-verdict-model.sh` (41 assertions), `test-ledger-checks.sh` (54 + 3), `test-old-findings.sh` (39 + 3), `test-prepush.sh` (50), `test-run-progress.sh` (46), and every other `test-*.sh`.
- The template's run on 9119609 is green in both jobs: https://github.com/edankert/project-os/actions/runs/50500977178. Its link check, started by hand, is green: https://github.com/edankert/project-os/actions/runs/50500398425.
- The template's run on e4ad1d8, which added the old and new split, is green: https://github.com/edankert/project-os/actions/runs/50513140428.
- The first validator, run over the 27 repos' working trees: 27 pass, supernote-figure-guides included. Before: 16.
- Not yet checked on GitHub: a flaky test being named on a run's page, and a run with `docs` green and `tests` red caused by a test note. Both are steps of [[TST-0053-A-Push-Gets-A-Docs-Verdict-And-A-Tests-Verdict-And-A-Flaky-Test-Is-Named|TST-0053]], which is not walked yet.
