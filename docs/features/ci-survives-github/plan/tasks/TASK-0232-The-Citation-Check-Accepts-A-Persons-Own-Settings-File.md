---
type: "[[task]]"
id: TASK-0232
aliases: ["TASK-0232"]
title: "The citation check accepts `.claude/settings.local.json`, a file that is never committed"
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

# The citation check accepts `.claude/settings.local.json`, a file that is never committed

The template's first CI run in two months, on 19efa3e, failed in the new `tests` job: `test-drift-checks.sh`, 2 of 10 assertions. HOOKS.md line 203 names `.claude/settings.local.json`, and the validator's CITATION check reports a cited path that resolves to no file. That file is a person's own Claude Code settings. It exists on the owner's Mac and is ignored by git, so the check passed there and failed on a fresh clone. supernote-tone-fill's CI printed the same warning on 2026-12-18.

## Definition of Done
- [x] `validate-docs.py` lists `settings.local.json` among the files a citation may name before the repo has them, with the reason.
- [x] Every template test script passes in a copy of the repo that holds only tracked files, which is what CI checks out.
- [x] The template's `validate-docs` workflow is green on GitHub.

## Result

2026-12-19: project-os 9745644. The template's validate-docs run on 9119609 is green in both jobs: https://github.com/edankert/project-os/actions/runs/50500977178
