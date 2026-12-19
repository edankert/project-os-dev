---
type: "[[task]]"
id: TASK-0225
aliases: ["TASK-0225"]
title: "The weekly link check fails only on a dead link in a document that is still in use"
status: doing
phase: ""
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
parent: "[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"
effort: "XS"
due: ""
depends: []
blocks: []
related: []
tests: ["[[TST-0053-A-Push-Gets-A-Docs-Verdict-And-A-Tests-Verdict-And-A-Flaky-Test-Is-Named]]"]
---

# The weekly link check fails only on a dead link in a document that is still in use

The weekly link-check workflow is red in 10 repos, for up to 12 weeks in a row, and nobody can fix it in the repo. The errors are sites that refuse robots (403, 405, 406) and pages that have gone from dated research notes under `docs/reference/`. Session start repeats "CI: link-check failed" every session, so a real failure there would go unnoticed.

## Definition of Done
- [x] `.github/workflows/link-check.yml` passes lychee `--accept 200..=299,403,405,406,429`, so a site that refuses robots counts as reachable.
- [x] It passes `--exclude-path docs/reference --exclude-path docs/archive`, so dated research notes and finished notes are not checked.
- [x] A comment above the arguments says why, naming the codes and the sites from FEAT-0044's Why section.
- [ ] A note outside those folders that links to a page answering 404 still fails the run. Checked by a manual run of the workflow (`workflow_dispatch`) on a scratch branch, or by lychee run locally with the same arguments.

## Steps
- [x] Change the workflow's `args:`.
- [ ] Check it against a note linking to a 403 site and a 404 page.
- [x] Note in the change note that your-health's local `--accept` becomes redundant after the sync.

## Notes

- your-health already carries `--accept 200..=299,403,429` in its own copy. The template sync replaces that file, so the template's list must include those codes.
- `docs/archive/` is already excluded from `rg` by `.ignore` (ISS-0102), but lychee does not read `.ignore`.

## Result

2026-12-19, in the template's working tree (not committed, not pushed): the arguments and the comment are in. `tools/sync/MANIFEST.yaml` now lists `link-check.yml` as `template`, not `seed`: as `seed` it was copied once and never updated, which is why your-health and project-os-deck each wrote their own `--accept` list and eight repos stayed red. A repo's own exclusions go in `.lycheeignore`.

Not done: the check against a 403 site and a 404 page. lychee is not installed on this Mac, and a manual run of the workflow needs a push, which waits for Edwin. The `--accept` form is the one your-health's copy has run with since ISS-0057.

2026-12-19, after the push: the link-check run started by hand on project-os 19efa3e is green (https://github.com/edankert/project-os/actions/runs/50500398425). The template has no link that answers 403 or 404, so that run does not show the two cases apart; the first weekly run in a repo that has both will. The task stays `doing` until TST-0053 is walked.
