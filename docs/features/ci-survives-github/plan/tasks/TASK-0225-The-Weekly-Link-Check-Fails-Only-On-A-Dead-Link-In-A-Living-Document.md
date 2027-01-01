---
type: "[[task]]"
id: TASK-0225
aliases: ["TASK-0225"]
title: "The weekly link check fails only on a dead link in a document that is still in use"
status: doing
phase: ""
owner: user:edwin
created: 2026-12-19
updated: "2026-12-19"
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
- [x] A note outside those folders that links to a page answering 404 still fails the run. Checked by a manual run of the workflow (`workflow_dispatch`) on a scratch branch, or by lychee run locally with the same arguments. Evidence: the probe run below.

## Steps
- [x] Change the workflow's `args:`.
- [x] Check it against a note linking to a 403 site and a 404 page. Evidence: the probe run below.
- [x] Note in the change note that your-health's local `--accept` becomes redundant after the sync.

## Notes

- your-health already carries `--accept 200..=299,403,429` in its own copy. The template sync replaces that file, so the template's list must include those codes.
- `docs/archive/` is already excluded from `rg` by `.ignore` (ISS-0102), but lychee does not read `.ignore`.

## Result

2026-12-19, in the template's working tree (not committed, not pushed): the arguments and the comment are in. `tools/sync/MANIFEST.yaml` now lists `link-check.yml` as `template`, not `seed`: as `seed` it was copied once and never updated, which is why your-health and project-os-deck each wrote their own `--accept` list and eight repos stayed red. A repo's own exclusions go in `.lycheeignore`.

Not done: the check against a 403 site and a 404 page. lychee is not installed on this Mac, and a manual run of the workflow needs a push, which waits for the owner. The `--accept` form is the one your-health's copy has run with since ISS-0057.

2026-12-19, after the push: the link-check run started by hand on project-os 19efa3e is green (https://github.com/edankert/project-os/actions/runs/50500398425). The template has no link that answers 403 or 404, so that run does not show the two cases apart; the first weekly run in a repo that has both will. The task stays `doing` until TST-0053 is walked.

2026-12-19, probe run: a scratch branch of project-os-dev held one file at the repo root with two links, a Substack page that answered 403 in the red run four days earlier and a Google address that answers 404. The link check, started by hand on that branch, failed with one error, the 404 link; the Substack link was among the 42 counted as successful (https://github.com/edankert/project-os-dev/actions/runs/50502241465). The branch is deleted.

## Handoff

- **Done:** every box above, in project-os ce7531a, synced here in aa6fab3. The link check is green on project-os and on project-os-dev's main.
- **Next:** The owner walks [[TST-0053-A-Push-Gets-A-Docs-Verdict-And-A-Tests-Verdict-And-A-Flaky-Test-Is-Named|TST-0053]]; step 5 covers this task. The task becomes `done` when that check is settled. After the walk, FEAT-0044 gets its independent review.
- **Set aside:** keeping the workflow `seed`-owned and fixing each repo's copy by hand. Ten repos were red and two had already written their own lists, so the file became template-owned.
- **Decided 2026-12-19:** all recommendations are followed, and the work is committed and pushed.

## Decision record

> [!note] Answered in the bar, asked by agent:claude — 2026-12-19 (user:edwin)
> 4 questions
> 1. FEAT-0044: how is a finding treated that a repo already had when a rule's date passes? Decided: it stays a warning, and only a new finding is an error. Nine of the ten red repos turn green this way, and the December batches (23rd and 24th) do not come. ADR-0011 changes.
> 2. TASK-0226: may the pre-push hook stop a push when the docs checks fail on its commit? Decided: yes, it refuses, and REQ-0040 is amended. This takes seconds and would have caught all four real docs failures on GitHub.
> 3. TASK-0227: does CI repeat a failed test and call it flaky when the repeat passes? Decided: yes, one retry, and REQ-0040 is amended. Some 10 runs that were red since July would have passed this way, and each run names its flaky tests. It can hide a real defect that comes and goes (RISK-0010).
> 4. Are the template changes committed and pushed, together with the 17 older commits that were never pushed? Decided: yes, one commit for each task, a push that includes those 17, and both workflow runs on GitHub are watched.

Answers 2, 3 and 4 match what is built. Answer 1 does not, and the difference is deliberate. Required the same day in the chat: a rule past its cutover date matters only at a release, and before that it blocks no commit and no push and gives no error. That is what [[TASK-0231-A-Rule-Past-Its-Date-Is-An-Error-Only-At-A-Release|TASK-0231]] built and [[ADR-0011-No-Permanent-Warning-Tier|ADR-0011]]'s amendment records. Under the card's option a new finding past the rule's date would be refused at the commit; as built it is a warning there and an error only in `validate-docs.sh --release`.

Clarified the same day: this was meant for the old findings only, and new ones must be fixed. [[TASK-0234-After-A-Rules-Date-An-Old-Finding-Warns-And-A-New-One-Is-An-Error|TASK-0234]] then built the card's answer for new findings: a new finding past the rule's date is an error at the commit, and an old finding warns, as the chat requirement says.
