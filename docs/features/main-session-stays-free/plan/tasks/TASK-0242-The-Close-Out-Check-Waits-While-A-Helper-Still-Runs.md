---
type: "[[task]]"
id: TASK-0242
aliases: ["TASK-0242"]
title: "The close-out check waits while a helper still runs"
status: done
phase: ""
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
parent: "[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"
effort: "S"
due: ""
depends: []
blocks: []
related: ["[[ISS-0056]]", "[[TASK-0240]]"]
tests: ["[[TST-0058-The-Close-Out-Check-Lets-A-Stop-Through-While-A-Helper-Runs]]"]
---

# The close-out check waits while a helper still runs

The main session can end its turn while helpers work. Today the close-out check (HC-006) sees the unfinished focus task and tells it to carry on. On 2026-12-29 it blocked a stop while two implementers were working.

## Definition of Done

- [x] `close-out-check.sh` exits with no output when the Stop input's `background_tasks` holds a helper that is still running: a sub-agent, or a workflow of sub-agents. A shell command, or a kind of task the hook does not know, is not a helper, and the hook then checks as it does today. It does so before the snapshot sync, the validator and the focus check.
- [x] A helper counts as running unless its `status` is `completed`, `failed`, `killed`, `stopped` or `cancelled`. This is the reading of `stillRunning` in `register.ts`, which also counts shell commands because an estimate may wait for one. A comment in each file names the other and this difference.
- [x] A missing `background_tasks`, one that is not a list, or a missing `jq` means nothing is running. The hook then checks as it does today.
- [x] The marker that a write happened stays in place. The first stop after the last task ends validates the notes, then blocks once on an unfinished focus task.
- [x] `HOOKS.md` states the exception under HC-006 and HC-007, with the reason, and that a shell command does not count. `ADAPTER.md`'s table row for the Stop hook says it too.
- [x] `test-hooks.sh` covers: a running helper; a helper with an unknown status; a running shell command, which does not let the stop through; a task of an unknown kind, likewise; only ended tasks; an empty list; a missing field; broken notes with a running helper, then without; and the marker after a waiting stop, then the block at the next stop.
- [x] Each new guard was removed once and made a test fail. Every `test-*.sh` script passes.

## Notes

- **HC-007 in that case:** the validation and the sync are skipped, not run and reported. The reasons are in [[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work|FEAT-0046]], "Decisions".
- A helper's own edits leave the same marker, because its hook input carries the main session's `session_id`.
- A finished helper wakes the main session, and that turn ends with a stop. That is the stop that does the check.
- **Limit:** a helper that writes only through the shell after the main session's turn ended leaves no marker. The plugin compares the files from the start of a turn to its end. The validation still runs at the next stop.
- Changed 2026-12-29, before building: the first plan counted every background task. A development server left running would then have switched the check off for the whole session. A long build is a helper's job under the rule of TASK-0241, and a main session that runs one itself gets the check it gets today: blocked once, then let through.
- `register.ts` needs no change in behaviour: it already leaves the estimate open while a task runs.
- Codex's hook is not changed.

## Outcome

Built on 2026-12-29, committed in project-os `1da37df`, not pushed and not synced.

**How a helper is told apart from a command:** the `type` field of each `background_tasks` entry. `subagent` and `workflow` are helpers; anything else is not. The source is `BackgroundTaskSummary` in the type declarations Claude Code 2.1.300 wrote for the plugin (`plugin/.claude-plugin/types/claude-code/index.d.ts`): `type` is a "friendly task-type label (e.g. 'shell', 'subagent', 'monitor', 'workflow')", and an unknown type falls back to its raw name. A summary of https://code.claude.com/docs/en/hooks.md also lists `teammate`, `cloud session` and `MCP task`. Those three are not helpers here, so the hook checks as usual while one runs.

`test-hooks.sh` passed with 136 assertions. Removing the helper exit, the type filter, `workflow`, the status filter, the list check and the object check each made it fail. No live Stop input was recorded.
