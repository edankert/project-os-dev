---
type: "[[risk]]"
id: RISK-0008
aliases: ["RISK-0008"]
title: "Each test command now runs in its own process group, so Ctrl-C no longer reaches it directly, and killing the group can stop more than the test"
status: open
owner: user:edwin
created: 2026-10-22
updated: 2026-10-22
source: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]] risk scan"]
likelihood: low
impact: medium
mitigation: ["The runner catches INT, TERM and HUP, stops the running command's group, records the run as interrupted, and exits", "The group is killed only on a timeout or when the runner is stopped, never after a command exits on its own", "TERM first, then KILL after a grace period, so a command can clean up"]
related: ["[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]", "[[REQ-0038-A-Test-Run-Can-Be-Watched-From-Outside-The-Runner]]"]
---

# Killing a timed-out command's process group can reach further than the test

## Description

`run-tests.py` now starts each command with `start_new_session=True`, so the command and everything it starts share one new process group, and a timeout kills that group. Two things change:

- Ctrl-C in the terminal goes to the terminal's process group, which no longer contains the command. Without handling, Ctrl-C would stop the runner and leave the command running, which is the 18-hour Gradle problem again.
- A process the command meant to outlive it, such as a Gradle daemon or an emulator started on purpose, is in the same group and is stopped when the command times out.

## Mitigation

- The runner handles INT, TERM and HUP: it stops the running command's group, marks the run `interrupted` in the progress file, and exits 130.
- The group is killed only when the command times out or the runner is stopped. A command that exits on its own leaves its group alone, so a warm Gradle daemon stays warm.
- TERM is sent first and KILL only after a grace period, so a command can shut down cleanly.

## Triggers

- A test that starts a long-lived helper and expects it to survive a timeout.
- A Gradle daemon or emulator that has to be restarted after every timed-out run.
