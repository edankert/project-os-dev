---
type: "[[feature]]"
id: FEAT-0045
aliases: ["FEAT-0045"]
title: "An agent says when it will need you again, as a clock time with a range, and corrects it as the work goes on"
status: doing
phase: ""
owner: user:edwin
created: 2026-12-29
updated: "2027-01-01"
source: ["Chat, 2026-12-29: two prompts, summarised under As requested"]
goal: "At the start of a long turn an agent says when the owner will be needed again, as a clock time with a range, and corrects it as the work goes on. The time is saved in one small file per session, so the line above the prompt and the cockpit can show it."
requirements: []
tasks: ["[[TASK-0239-An-Agent-States-And-Saves-When-It-Will-Need-You-Again]]", "[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]", "[[TASK-0244-The-Estimate-History-Leaves-Out-Waiting-And-Marks-A-Stopped-Job]]", "[[TASK-0245-The-Agent-Is-Reminded-To-Revise-Its-Estimate-When-A-Task-Finishes]]"]
release: ""
acceptance_exception: ""
acceptance: "[[TST-0054-An-Agent-Says-When-It-Will-Need-You-Again-And-Keeps-The-Time-Current]]"
design: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[project-os-cockpit#FEAT-0189-The-Cockpit-Shows-When-Each-Project-Will-Need-You-Again]]", "[[FEAT-0041-Project-Os-Mod]]", "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]", "[[REQ-0026]]", "[[RISK-0006-The-Project-Os-Mod-Runs-Unsandboxed-In-Every-Session-On-A-New-Interface]]"]
---

# An agent says when it will need you again

## Goal

An agent that starts a long turn tells the owner when he will be needed again, for example "back ~14:40, between 14:25 and 15:10". It corrects the time as the work goes on. He can then plan other work around it.

"Back" means the moment the owner is needed again: a question, a permission, or a result to look at. It is not only the moment the work is finished.

## As requested

> [!note] Required — 2026-12-29, first prompt
> An agent estimates the time until the owner has to step in again. A rough figure is fine at the start; it is refined as the agent learns more or finishes tasks. The purpose: knowing how long there is for other work in between.

> [!note] Decided — 2026-12-29, second prompt
> The feature is filed and a first version is built. The estimate must show in the cockpit, in the workers section and in the projects section, where the present LLM activity stands. Left open: whether the code goes in the cockpit alone or in project-os too. The way agents work also changes: each project gets a single main agent that can always be spoken to and hands work to others. That part was to be reviewed, with a proposal.

The second prompt also covers one main agent per project that delegates to others. That part is not filed here: it is [[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work|FEAT-0046]].

## Scope

All of it is built in the template, `~/Dev/repos/project-os`. The cockpit's half, the two cards, is [[project-os-cockpit#FEAT-0189-The-Cockpit-Shows-When-Each-Project-Will-Need-You-Again]].

1. [[TASK-0239-An-Agent-States-And-Saves-When-It-Will-Need-You-Again|TASK-0239]]: `tools/scripts/estimate.py`, the rule in `LIFECYCLE.md`, the new `tools/instructions/ESTIMATES.md`, and `test-estimate.sh`.
2. [[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It|TASK-0240]]: the project-os mod shows the time on the project line and closes the estimate when the turn ends; the hand-over reminder names `estimate.py`; their tests.
3. [[TASK-0244-The-Estimate-History-Leaves-Out-Waiting-And-Marks-A-Stopped-Job|TASK-0244]], added 2026-12-29 after a review: the history leaves out waiting, marks a stopped job and records the model, and the project line never shows a time that has passed.
4. [[TASK-0245-The-Agent-Is-Reminded-To-Revise-Its-Estimate-When-A-Task-Finishes|TASK-0245]], added 2026-12-29 at the owner's request: the main session is reminded to revise its open estimate when a task or a helper finishes. The hook is `estimate-reminder.sh`, contract HC-016 in `HOOKS.md`.

Out of scope: learning from past estimates, a list of sessions sorted by return time, estimates per sub-agent, notifications, Codex, and the one-main-agent mechanism.

## The file contract

The contract's one home is `tools/instructions/ESTIMATES.md` in the template. What follows is its summary, brought up to date with TASK-0244 on 2026-12-29. The cockpit reads these files and never writes them.

`.project-os/estimates/<session id>.json`. The folder ignores itself in git like the rest of `.project-os/`, and every write is atomic.

```json
{
  "format": "project-os/estimate",
  "version": 1,
  "session": "<id>",
  "item": "TASK-0239",
  "started": "…Z",
  "updated": "…Z",
  "back": "…Z",
  "earliest": "…Z",
  "latest": "…Z",
  "may_need": "one short sentence",
  "finished": null,
  "revisions": [{"at": "…Z", "back": "…Z", "earliest": "…Z", "latest": "…Z"}]
}
```

- `item` and `may_need` may be `null`. `finished` is `null` or a time.
- Times are UTC ISO with `Z`.
- A reader ignores unknown keys, and shows an unknown `version` as nothing.

`.project-os/estimates/history.jsonl`: one line is appended when an estimate finishes. It holds `session`, `item`, `started`, `finished`, `minutes` (actual), `first` {back, earliest, latest}, `last` {back, earliest, latest} and `revisions` (a count). TASK-0244 added three keys: `waited` (the minutes the turn stood still for the person, `null` when nobody watched the whole job), `stopped` (`true` when the person stopped the turn) and `model` (`null` when it is not known). The additions keep format version 1, and a line written earlier has none of them. Nothing reads the file yet.

`.project-os/estimates/<session id>.watch`: the project-os plugin's record of the session's waits and model. Only `--finish` reads it.

`.project-os/estimates/<session id>.reminded`: when the reminder of TASK-0245 last spoke, in Unix seconds. Only `estimate.py --remind` reads and writes it.

**When an estimate finishes.** Claude Code's Stop hook input carries `background_tasks`: the tasks still in flight, each with an id, a type such as "subagent" or shell, a status and a description (https://code.claude.com/docs/en/hooks.md). When the main session's turn ends, the mod runs `--finish` only if no background task is still running and no other hook blocked the stop. Otherwise the estimate stays open, because work goes on after the turn. A turn the person stopped, with Esc for example, is finished at once and marked `stopped`, also with background tasks running. So for a reader, an open estimate on an idle session means helpers are still working.

Two points the contract leaves open, with the reading taken here:

- **A new estimate after a finished one starts fresh.** It gets a new `started` and an empty `revisions`. Only an open estimate is revised.
- **Only the main session estimates.** A sub-agent's shell carries the main session's `CLAUDE_CODE_SESSION_ID` (seen 2026-12-29), so a sub-agent that ran `estimate.py` would overwrite the main session's time. `ESTIMATES.md` says so.

## Acceptance

1. `estimate.py --minutes 25 --range 15-40` saves the current session's estimate in the format above and prints one sentence with local clock times. A second call keeps `started` and adds to `revisions`.
2. `estimate.py --finish` sets `finished` and appends one line to `history.jsonl`. A second `--finish` appends nothing.
3. `estimate.py --segment` prints "back ~14:40" for an open estimate, "12 min over, was 14:40" once `latest` has passed, and nothing when there is no open estimate. TASK-0244 changed the wording; `ESTIMATES.md` lists every text.
4. `LIFECYCLE.md`, "Execution", states the rule, and `test-word-budgets.sh` passes with its budgets unchanged.
5. The project line shows the segment. When the main session's turn ends, the estimate is finished, unless a background task is still running or another hook blocked the stop. With `PROJECT_OS_NO_LINE` set, the line is not drawn and the estimate is still finished.
6. The hand-over reminder names `estimate.py` when the session has no open estimate, and does not when it has one.
7. When a background helper finishes, or the main session sets a task note to `done`, the main session is asked to revise its open estimate or to say that it still holds. A sub-agent hears nothing, and neither does a session without an open estimate or one that saved in the last two minutes.

## Impact analysis

Checked: REQ-0026 (word budgets), REQ-0038 and FEAT-0042 (the other files in `.project-os/`), FEAT-0041 with REFERENCE-PROJECT-LINE-CONTRACT (the project line), and HC-013 in `HOOKS.md`.

- **Tension with [[REQ-0026]].** `LIFECYCLE.md` holds 999 words and must stay under 1,000, so the new rule has no room. The generated Cursor copy has its own limit of 1,040. TASK-0239 makes room by shortening other text in the file without dropping a rule. Raising the budget would be the owner's decision.
- **No conflict with the project line contract.** The time is one more project-os fact on its own line; the `segment:*` keys do not change.
- **No conflict with HC-013.** The hook stays plain bash; it gains one file read, and only on the calls where it already speaks.
- **Phase:** none, as for FEAT-0041 to FEAT-0044. It needs no later phase's work.

No requirement is written: the criteria above are this feature's own, and the lasting contract lives in `ESTIMATES.md`.

## Risk scan

One trigger applies: a new artifact path, `.project-os/estimates/`. It adds no hazard that needs its own note, because the folder already exists, ignores itself in git, and a reader that finds nothing shows nothing. The mod does one more thing at the end of every turn, which is [[RISK-0006-The-Project-Os-Mod-Runs-Unsandboxed-In-Every-Session-On-A-New-Interface|RISK-0006]]'s hazard; the call gets a timeout and fails quietly. No new dependency, required environment variable, credential or licence. TASK-0245 adds one optional variable, `PROJECT_OS_ESTIMATE_REMINDER`, and a hook that fails open; neither needs a risk note.

## Known limits of the first version

- **A permission prompt from a background helper counts as waiting.** It is added to `waited` while a main turn runs, although that turn may not be standing still. Between main turns it is not counted.
- **A background task that never ends keeps the estimate open.** A development server left running in a background shell is one. The time then stays on show after the turn, and from two hours past the expected time reads `overdue, was Tue 14:40`.

TASK-0244 removed two earlier limits on 2026-12-29: the history now says how long the turn waited for the owner, and a turn stopped with Esc now closes its estimate.

## Open questions

1. A session working in a second git worktree would write its estimate under that worktree, where the cockpit does not look. Default: not handled in the first version.

## Verification

Built and tested on 2026-12-29, committed in project-os `ff8b5ab` and not pushed; the results are in [[CHG-20261229-An-Agent-Says-When-It-Will-Need-You-Again]]. TASK-0244 followed the same day, committed in project-os `b6ef95d`, not pushed and not synced to any repo; see [[CHG-20261229-The-Line-Above-The-Prompt-Never-Shows-A-Passed-Time]]. TASK-0245 was built and tested the same day; see [[CHG-20261229-The-Agent-Is-Reminded-To-Revise-Its-Estimate]]. Still owed: the owner's run of TST-0054 and the independent review, so the feature stays `doing`.

## Links

- Tasks: [[TASK-0239-An-Agent-States-And-Saves-When-It-Will-Need-You-Again|TASK-0239]], [[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It|TASK-0240]], [[TASK-0244-The-Estimate-History-Leaves-Out-Waiting-And-Marks-A-Stopped-Job|TASK-0244]]
- Acceptance check: [[TST-0054-An-Agent-Says-When-It-Will-Need-You-Again-And-Keeps-The-Time-Current|TST-0054]]
- The cockpit's half: [[project-os-cockpit#FEAT-0189-The-Cockpit-Shows-When-Each-Project-Will-Need-You-Again]]

## Decision record

> [!note] Answered in the bar, asked by agent:claude — 2026-12-29 (user:edwin)
> 1. Is step 1 of the main-agent proposal built, and is it tried in a single project first? Decided: it is built for all projects and arrives with the next sync. This is faster; the accepted cost is that an error in the rule reaches every project.
> 2. When do the return times, which work in project-os-dev and the cockpit, go to the other projects? Decided: only after the owner has restarted the cockpit, followed a job of some ten minutes there and approved what it shows. Until then nothing is copied or pushed.

> [!note] Answered in the bar, asked by agent:claude — 2027-01-01 (user:edwin)
> 1. Are the three commits that take a person's words out of the notes pushed? Decided: yes. Older commits on GitHub keep the old text.
> 2. Are the notes of [[TASK-0238-The-Subagents-Run-On-Opus-5-6-And-Sonnet-5-6]] and the card answer in [[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]] rewritten and committed? Decided: yes. The drafts in `docs/reference/` stay uncommitted.
> 3. Is the last comment in the template that names a person rewritten, and does the check for such notes reach project-os-dev? Decided: yes, after the notes in point 2. Only project-os-dev is synced.
