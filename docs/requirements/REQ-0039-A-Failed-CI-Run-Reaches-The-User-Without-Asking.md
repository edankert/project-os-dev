---
type: "[[requirement]]"
id: REQ-0039
aliases: ["REQ-0039"]
title: "A failed or running CI run on the branch reaches the user at session start and on the status line, without anyone asking"
status: approved
phase: ""
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["The owner, 2026-10-22, items 4, 6 and 7 of the request that FEAT-0042 builds", "The owner, 2026-10-22: no ISS note is created when CI fails; the CI line keeps showing until a later run is green"]
priority: high
scope: "tools/scripts/ci-status.py, the session-start orientation, the status-line segment and the pre-push hook"
acceptance:
  - "ci-status.py saves the latest run of each workflow on the current branch to .project-os/ci/latest.json, with the failing test IDs when the run uploaded its progress file"
  - "With no gh, no network or no login, ci-status.py says so and exits 0"
  - "Session start prints one line per workflow whose latest run failed or is running, naming the workflow, commit, age, failing test IDs and URL, and refetches only a result older than five minutes"
  - "The segment shows CI ✗ until a later run of that workflow is green"
  - "After a push the pre-push hook tells the agent to run ci-status.py --wait, which polls until the run ends and reports"
implements: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
verifies: []
related: ["[[RISK-0007-Session-Start-And-The-Status-Line-Depend-On-GitHub-And-Gh]]"]
tests: ["[[TST-0050-The-CI-Status-Script-Names-A-Failed-Run-And-Fails-Nothing-Without-Gh]]"]
---

# A failed CI run reaches the user without asking

## Statement

When the latest CI run of a workflow on the current branch failed or is still running, the next session start SHALL say so in one line, and the status-line segment SHALL show it until a later run of that workflow is green. The fetch SHALL be cheap and bounded: a result younger than five minutes is reused, and a missing `gh`, network or login fails nothing. No `ISS-*` is created for a failed run (the owner, 2026-10-22).

## Acceptance Criteria

- [ ] `ci-status.py` saves each workflow's latest run on the branch, with failing test IDs from the uploaded progress file — evidence:
- [ ] No `gh`, no network or no login: it says so and exits 0 — evidence:
- [ ] Session start prints the line for a failed or running workflow, reusing a result younger than five minutes — evidence:
- [ ] The segment shows `CI ✗` until a later run is green — evidence:
- [ ] The pre-push hook names `ci-status.py --wait`, which polls and reports — evidence:

## Traceability

- Implements: [[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]
- Verified by: `../project-os/tools/scripts/test-ci-status.sh` ([[TST-0050-The-CI-Status-Script-Names-A-Failed-Run-And-Fails-Nothing-Without-Gh|TST-0050]])
