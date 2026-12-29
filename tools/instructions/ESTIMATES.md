---
type: instruction
id: INSTR-ESTIMATES
status: active
owner: group:maintainers
created: 2026-12-29
updated: 2026-12-29
tags: [instructions]
---

# When the person is needed again

At the start of a long job an agent says when it will need the person again, and saves that time with `tools/scripts/estimate.py`. The line above the Claude Code prompt and the cockpit show it, so the person can plan other work around it. This file defines the rules and the file format, once (project-os-dev FEAT-0045).

## Rules

- **When.** A job expected to take over about five minutes starts by telling the person when they are needed again: a clock time on their local clock, a range, and what might need them sooner. Save it in the same step.
- **What "back" means.** The moment the person is needed again: a question, a permission, or a result to look at. It is not only the moment the work is finished.
- **Revise** when a task finishes, when a long run starts, or when the range will be missed. Say the new time, or that the old one still holds. In Claude Code a hook reminds the main session when a helper finishes and when it sets a task note to `done` (`HOOKS.md`, HC-016).
- **Estimate your own speed**, not a person's. A rough first time is fine.
- **Only the main session estimates.** A sub-agent's shell carries the main session's session id, so a sub-agent that ran the script would overwrite the main session's time.
- **Needed while helpers still run.** When you end a turn with something only the person can answer while sub-agents or background commands are still running, run `estimate.py --finish` first: they are needed now.
- **A second git worktree** shows no estimate in this version. The script saves nothing there and says so; still tell the person the time.

## The script

Run it from the session's repo root.

```
python3 tools/scripts/estimate.py --minutes 25 --range 15-40 [--item TASK-0239] [--may-need "a permission for the push"]
python3 tools/scripts/estimate.py --finish     close the open estimate
python3 tools/scripts/estimate.py --segment    the text for a status line, or nothing
python3 tools/scripts/estimate.py --show       the saved file
```

`--segment` never shows a time that has passed as one still to come:

| Now | It prints |
|---|---|
| Up to the expected time | `back ~14:40` |
| After it, up to the latest time | `any moment, by 15:10` |
| After the latest time | `12 min over, was 14:40`; from an hour, `1 h 20 min over, was 14:40`. Both count from the expected time |
| Two hours or more after the expected time, and after the latest time | `overdue, was Tue 14:40` |

A clock time on another day names the day, as in `back ~Wed 02:10`, also in the sentence that saving prints. `overdue` always names it, because a reader stops re-reading that text.

The plugin also uses `--watch SINCE [--waits FROM-TO,...] [--model M]` ("What the plugin watches" below), and adds `--stopped` and `--model` to `--finish`. The hook of HC-016 uses `--remind`.

`--minutes` and `--range` count from now, and saving prints one sentence with the clock times to tell the person. An `--item` or `--may-need` left out of a revision keeps what was saved; an empty one clears it. The session comes from `CLAUDE_CODE_SESSION_ID` or `--session`; with neither, the script says so and writes nothing.

## The estimate file, format version 1

`.project-os/estimates/<session id>.json`, where any character outside letters, digits, `_`, `.` and `-` in the id becomes `_`. The folder ignores itself in git like the rest of `.project-os/` (`TEST-RUNS.md`, "Where the files are"), and every write is atomic. Readers never write these files. `<session id>.reminded` beside one holds when the reminder last spoke (HC-016); only `--remind` uses it.

```json
{
  "format": "project-os/estimate",
  "version": 1,
  "session": "<id>",
  "item": "TASK-0239",
  "started": "2026-12-29T13:00:00Z",
  "updated": "2026-12-29T13:00:00Z",
  "back": "2026-12-29T13:25:00Z",
  "earliest": "2026-12-29T13:15:00Z",
  "latest": "2026-12-29T13:40:00Z",
  "may_need": "one short sentence",
  "finished": null,
  "revisions": [{"at": "2026-12-29T13:10:00Z", "back": "…Z", "earliest": "…Z", "latest": "…Z"}]
}
```

- `item` and `may_need` may be `null`. `finished` is `null` or a time.
- Times are UTC ISO with `Z`. A person is told local clock times.
- `revisions` holds each estimate after the first. An estimate saved after a finished one starts fresh, with a new `started` and no revisions.
- A reader ignores unknown keys, and shows an unknown `version` as nothing. The script also keeps the first estimate under a `first` key for the history.

`.project-os/estimates/history.jsonl`: one line is appended when an estimate finishes. It holds `session`, `item`, `started`, `finished`, `minutes` (actual), `first` {back, earliest, latest}, `last` {back, earliest, latest}, `revisions` (a count) and three keys added later:

- `waited`: the minutes of `minutes` during which the main session's turn stood still for the person. It is `null` when nobody watched the whole job, so 0 means there was no wait.
- `stopped`: `true` when the person stopped the turn.
- `model`: the session's model at the end, or `null` when it is not known.

Nothing reads the file yet. A line written before these keys has none of them.

## What the plugin watches

In Claude Code the project-os plugin keeps `.project-os/estimates/<session id>.watch`, which only `--finish` reads: `since` (from when it has seen the session's state), `waits` (pairs of Unix seconds) and `model`. A wait runs while a main turn is running and Claude Code reports a permission prompt, a question dialog, a sandbox request, a goal proposal or a worker's request. A finish counts the part of each wait that falls inside the job. It writes `waited: null` when `since` is later than the job's start, as after a plugin reload, or when the file is missing, as without the plugin.

## When an estimate finishes

In Claude Code the project-os plugin runs `--finish` when the main session's turn ends, unless a background task is still running or another hook kept the turn going (`../adapters/claude-code/ADAPTER.md`, "What the plugin does"). A turn the person stopped, with Esc for example, is finished at once and marked `stopped`, also with background tasks running. So for a reader, an open estimate on an idle session means helpers are still working. A tool without the plugin finishes its estimate by running `--finish` itself.

## Known limits of the first version

- A permission prompt from a background helper is counted in `waited` while a main turn is running, although that turn may not be standing still. Between main turns it is not counted.
- A background task that never ends, such as a development server, keeps the estimate open.
