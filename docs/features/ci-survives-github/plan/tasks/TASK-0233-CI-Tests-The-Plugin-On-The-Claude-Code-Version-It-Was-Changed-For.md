---
type: "[[task]]"
id: TASK-0233
aliases: ["TASK-0233"]
title: "CI tests the project-os plugin on Claude Code 2.1.330, the version it was changed for"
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

# CI tests the project-os plugin on Claude Code 2.1.330, the version it was changed for

The template's CI run on 9745644 failed in its last step, `claude plugin test`: 2 of 40 tests. Both are about another plugin's facts joining the project line. The plugin was changed for Claude Code 2.1.330 on 2026-11-21 (project-os-cockpit TASK-0838, template commits 0f3176b and 9589806), and ADAPTER.md says so. The version CI installs, and the one `plugin.json` names, stayed at 2.1.300. Those commits were not pushed until 2026-12-19, so no CI run had shown it. On this Mac, Claude Code 2.1.353 passes all 40.

## Definition of Done
- [x] `plugin.json` and `.github/workflows/validate-docs.yml` both name 2.1.330, changed in one commit, as ADAPTER.md "Moving the tested version" requires. The live-session check that rule asks for is the one ADAPTER.md records for 2.1.330 on 2026-11-21.
- [x] The template's `validate-docs` workflow is green on GitHub, which runs `claude plugin validate` and `claude plugin test` on 2.1.330.

## Result

2026-12-19: project-os 9119609. The template's validate-docs run on 9119609 is green in both jobs: https://github.com/edankert/project-os/actions/runs/50500977178
