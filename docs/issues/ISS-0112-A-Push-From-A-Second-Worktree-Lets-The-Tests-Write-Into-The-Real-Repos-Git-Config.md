---
type: "[[issue]]"
id: ISS-0112
title: "A push from a second worktree lets the tests write into the real repo's git config"
status: triage
phase:
owner: unassigned
created: 2026-12-19
updated: 2026-12-19
source: []
reported_by: "agent"
question: ""
severity: high
component: "tools/scripts/hooks/pre-push"
parent: ""
related: ["FEAT-0044", "FEAT-0043"]
tests: []
---

# A push from a second worktree lets the tests write into the real repo's git config

## Problem
A `git push` from a second worktree of project-os-cockpit left the main checkout unusable. Every git command there answered "fatal: this operation must be run in a work tree". The repo's `.git/config` had gained `bare = true` and a `[user]` section naming "T" with the address t@example.com. The worktree's own index listed all 3,127 tracked files as deleted. No commit, branch or tag was changed.

## Repro
1. In project-os-cockpit, `git worktree add <path> origin/main`.
2. In that worktree, link `.venv` to the main checkout's and run `git push origin HEAD:main`. The pre-push hook runs the declared test commands.
3. In the main checkout, run `git status`.

Seen once, on 2026-12-19 at 18:02 UTC. Not reproduced a second time.

## Expected
The tests the pre-push hook starts write only into their own temporary folders, whichever checkout the push comes from.

## Actual
The tests wrote into the shared `.git/config` and the worktree's index. The same hook, run twice that day from the main checkout, changed nothing.

## Evidence
- `.git/config` modified at 18:02, during the hook's test run, with `bare = true` and `[user] email = t@example.com, name = T`. Those are values a test fixture sets with `git init` and `git config` in a temporary folder.
- Likely cause, not verified: git starts a hook with `GIT_DIR` set. From the main checkout it is the relative `.git`, so a test's `git init` in a temporary folder makes a new repo there. From a second worktree it is an absolute path into the real repo, so the same commands act on the real repo. `run-tests.py` passes the hook's environment on to each test command.
- Seven test commands also failed in that run (among them `tests/test_publication_ladder.py` and `tests/test_gate_delta.py`, which build git fixtures) and pass from the main checkout.
- The repair was `git config --file .git/config core.bare false`, removing the `[user]` section, and `git reset` in the worktree.

## Next Actions
- [ ] Confirm the cause in a throwaway repo with a second worktree.
- [ ] If confirmed: the pre-push hook, or `run-tests.py`, starts test commands without the `GIT_*` variables git gave the hook. Add a test that pushes from a second worktree.
- [ ] Agents work in worktrees under `.claude/worktrees/`; until this is fixed, a push from one can do the same.
