---
type: "[[task]]"
id: TASK-0228
aliases: ["TASK-0228"]
title: "The validate-docs workflow runs the docs checks and the tests as two jobs, so a red run names which failed"
status: doing
phase: ""
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
parent: "[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"
effort: "S"
due: ""
depends: []
blocks: []
related: ["[[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]"]
tests: ["[[TST-0053-A-Push-Gets-A-Docs-Verdict-And-A-Tests-Verdict-And-A-Flaky-Test-Is-Named]]"]
---

# The validate-docs workflow runs the docs checks and the tests as two jobs, so a red run names which failed

Today the product tests run inside the one job named validate-docs. A failing Jest or Gradle test shows as "validate-docs failed", and it also stops `sync-snapshot.py --check` and `generate-adapters.py --check` from running, so the docs get no verdict on that push.

## Definition of Done
- [x] `.github/workflows/validate-docs.yml` keeps the workflow name `validate-docs` and has two jobs that run side by side.
- [x] Job `docs`: the validator, `sync-snapshot.py --check`, `generate-adapters.py --check` and the Codex adapter contracts (`test-codex-adapter.sh`).
- [x] Job `tests`: the JDK and Python setup steps, the declared suite (`run-tests.py --ci`), the upload of the run file, the template's own test scripts, and the plugin check. The steps that run only in the template keep their `if: github.repository == 'edankert/project-os'`.
- [x] The run-file artifact keeps a name `ci-status.py` finds (`project-os-test-run-*`).
- [ ] On a push with a failing test, the run page shows `docs` green and `tests` red, and `ci-status.py` names the failing test from the artifact, or the job `tests` when there is no artifact.
- [x] TEST-RUNS.md and any note that names the single job `validate-docs` say "the tests job" where they mean the tests.

## Steps
- [x] Split the workflow
- [ ] Push it to a scratch branch of the template with one failing test, and look at the run
- [x] Update the docs that name the job

## Notes

- REQ-0039 (impact analysis): `ci-status.py` reads runs per workflow and falls back to the failing jobs' names when no artifact names a test, so a red `docs` job shows as "job docs". No change to REQ-0039 is needed.
- The artifact's name uses `${{ github.job }}`, so it becomes `project-os-test-run-tests`. `ci-status.py` matches `project-os-test-run-*`.

## Result

2026-12-19, in the template's working tree (not committed, not pushed): the workflow has the two jobs, and both files parse as YAML with the expected steps in each job. The `tests` job also gained the Node setup step (`package-lock.json` present: Node 20 and `npm ci`). Eight Supernote plugin repos each carried that step as a local edit to this template-owned file; without it in the template, the next sync would report all eight as diverged, or with `--force` remove the step and make every `npm test` unrunnable.

Not done: the run on GitHub with one failing test. It needs a push, which waits for the owner. project-os-dev and your-trainer keep their own edited copies of this file and need a merge by hand at the next sync.

2026-12-19, after the push: the template's run on 9119609 shows the two jobs, `docs` and `tests`, both green (https://github.com/edankert/project-os/actions/runs/50500977178). The first two runs were red in `tests` only, with `docs` green, for TASK-0232 and TASK-0233; `ci-status.py --wait` printed "job tests" each time. project-os-dev's own copy is merged by hand into the same two jobs. The task stays `doing` until TST-0053 is walked.
