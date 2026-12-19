---
type: "[[task]]"
id: TASK-0237
aliases: ["TASK-0237"]
title: "The project line counts review-stale only when it is an error"
status: done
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
tests: []
---

# The project line counts review-stale only when it is an error

The line above the Claude Code prompt shows "N validator errors · N review-stale". The plugin's `parseValidator` (`tools/adapters/claude-code/plugin/hooks/register.ts`, about line 191) counts every validator line that contains `[REVIEW-STALE]`, warning or error. Since TASK-0234 a REVIEW-STALE finding the repo already had is a warning. The line would go on showing it as "1 review-stale" beside "0 validator errors", which reads as something still wrong. Edwin, 2026-12-19: "review the cockpit to ensure this will also fix the cockpit reported errors if we hit these expiration dates."

The comment at that place says REVIEW-STALE is an error "from 2026-11-18"; the validator's date is 2026-12-17, and since TASK-0234 it depends on whether the finding is old.

## Definition of Done
- [x] `parseValidator` counts review-stale only from lines that start with `ERROR`. A `WARN  [REVIEW-STALE]` line adds nothing to the line. The comment says the rule as it now is.
- [x] The plugin's tests (`tools/adapters/claude-code/plugin/tests/project-os.test.ts`) cover both: an ERROR line is counted once as review-stale and not as a validator error; a WARN line is not counted.
- [x] `claude plugin validate` and `claude plugin test` pass on the installed Claude Code (run as `command claude plugin test tools/adapters/claude-code/plugin`; the shell alias adds an option that breaks it). CI runs them on 2.1.330.
- [x] `tools/adapters/claude-code/ADAPTER.md` says what the review-stale part counts, if it describes the line's facts.

## Result

The review-stale number on the project line now counts only `ERROR [REVIEW-STALE]` lines. A `WARN  [REVIEW-STALE]` line, which is how a finding the repo already had prints outside the release check, adds nothing. An error line is still counted once, as review-stale, and not also as a validator error. The comment in `parseValidator` now says this rule and names TASK-0234.

- Tests: the shared validator output in `project-os.test.ts` now holds one `ERROR [REVIEW-STALE]` line and one `WARN  [REVIEW-STALE]` line, and the two line tests still expect "2 validator errors · 1 review-stale". A new test checks that a lone warning gives 0 errors and 0 review-stale. `command claude plugin test tools/adapters/claude-code/plugin`: 41 pass, 0 fail.
- `command claude plugin validate tools/adapters/claude-code/plugin` passes with warnings (no icon, and the hooks module is not checked) on Claude Code 2.1.353.
- `ADAPTER.md`, under "The project line above the prompt", says the review-stale number counts the validator's `REVIEW-STALE` errors and leaves out its warnings.
- The line still shows "0 review-stale" when nothing is counted; the note asked only that a warning not be counted.
- Landed in project-os 81d8a86. Evidence: the plugin tests, 41 pass, and the template's run is green: https://github.com/edankert/project-os/actions/runs/50515911914.
