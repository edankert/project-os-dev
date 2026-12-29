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

At the start of a long turn an agent says when it will need the person again, and saves that time with `tools/scripts/estimate.py`. The line above the Claude Code prompt and the cockpit show it, so the person can plan other work around it. This file defines the rules and the file format, once (project-os-dev FEAT-0045).

## Rules

- **When.** A turn expected to take over about five minutes starts by telling the person when they are needed again: a clock time on their local clock, a range, and what might need them sooner. Save it in the same step.
- **What "back" means.** The moment the person is needed again: a question, a permission, or a result to look at. It is not only the moment the work is finished.
- **Revise** when a task finishes, when a long run starts, or when the range will be missed. Say the new time, or that the old one still holds.
- **Estimate your own speed**, not a person's. A rough first time is fine.
- **Only the main session estimates.** A sub-agent's shell carries the main session's session id, so a sub-agent that ran the script would overwrite the main session's time.
- **Needed while helpers still run.** When you end a turn with something only the person can answer while sub-agents or background commands are still running, run `estimate.py --finish` first: they are needed now.
- **A second git worktree** shows no estimate in this version. The script saves nothing there and says so; still tell the person the time.

## The script

Run it from the session's repo root.

```
python3 tools/scripts/estimate.py --minutes 25 --range 15-40 [--item TASK-0239] [--may-need "a permission for the push"]
python3 tools/scripts/estimate.py --finish     close the open estimate
python3 tools/scripts/estimate.py --segment    "back ~14:40", "later than expected, was 14:40", or nothing
python3 tools/scripts/estimate.py --show       the saved file
```

`--minutes` and `--range` count from now, and saving prints one sentence with the clock times to tell the person. An `--item` or `--may-need` left out of a revision keeps what was saved; an empty one clears it. The session comes from `CLAUDE_CODE_SESSION_ID` or `--session`; with neither, the script says so and writes nothing.

## The estimate file, format version 1

`.project-os/estimates/<session id>.json`, where any character outside letters, digits, `_`, `.` and `-` in the id becomes `_`. The folder ignores itself in git like the rest of `.project-os/` (`TEST-RUNS.md`, "Where the files are"), and every write is atomic. Readers never write these files.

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

`.project-os/estimates/history.jsonl`: one line is appended when an estimate finishes. It holds `session`, `item`, `started`, `finished`, `minutes` (actual), `first` {back, earliest, latest}, `last` {back, earliest, latest} and `revisions` (a count). Nothing reads it yet.

## When an estimate finishes

In Claude Code the project-os plugin runs `--finish` when the main session's turn ends, unless a background task is still running or another hook kept the turn going (`../adapters/claude-code/ADAPTER.md`, "What the plugin does"). So for a reader, an open estimate on an idle session means helpers are still working. A tool without the plugin finishes its estimate by running `--finish` itself.

## Known limits of the first version

- The recorded time is the end of the turn. A permission prompt halfway needs the person earlier.
- A turn stopped with Esc sends no Stop, so its estimate stays open until the session's next turn ends.
- A background task that never ends, such as a development server, keeps the estimate open.
