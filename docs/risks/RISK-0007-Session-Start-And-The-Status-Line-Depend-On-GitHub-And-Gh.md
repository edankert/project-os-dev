---
type: "[[risk]]"
id: RISK-0007
aliases: ["RISK-0007"]
title: "Session start and the status line depend on GitHub and gh, which can be slow, missing or logged out"
status: open
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]] risk scan"]
likelihood: medium
impact: medium
mitigation: ["The session-start fetch is skipped when the cached result is younger than five minutes", "Every gh call has a timeout; the session-start fetch has a total budget of a few seconds", "The status line and segment read only the cache and never call gh", "No gh, no network or no login: the script says so once and exits 0", "PROJECT_OS_CI_STATUS=0 turns the fetch off for a repo or a machine"]
related: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]", "[[REQ-0039-A-Failed-CI-Run-Reaches-The-User-Without-Asking]]"]
---

# Session start and the status line depend on GitHub and gh

## Description

Before FEAT-0042, a session start read only local files. Now it may call `gh run list` and `gh run download`, which go over the network to GitHub. A slow network, an expired login, a rate limit or a missing `gh` could make every session start slow, or print an error at the top of every session. The status line is redrawn often; if it called the network it would be slower still.

## Mitigation

- A cached result younger than five minutes is reused, so most session starts make no network call.
- Each `gh` call has a timeout, and the session-start fetch stops after a few seconds in total. What did not arrive shows without test IDs, or not at all.
- `test-status.py --segment` and the project-os mod's line read only `.project-os/ci/latest.json`. The mod refreshes it in the background, between turns.
- With no `gh`, no network or no login, `ci-status.py` prints one sentence saying so and exits 0. At session start it prints nothing.
- `PROJECT_OS_CI_STATUS=0` turns the fetch off.
- A repo whose `origin` is not on GitHub is never fetched.

## Triggers

- A session start that takes noticeably longer after a template sync.
- An error from `gh` printed in a session's orientation.
- GitHub changing the JSON fields `gh run list --json` returns.
