---
type: "[[feature]]"
id: FEAT-0046
aliases: ["FEAT-0046"]
title: "You can talk to the main session at any time while helpers do the work"
status: doing
phase: ""
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[One-Main-Agent-Per-Project-2026-12-29]], step 1", "Cockpit card d7b6114c82a5, 2026-12-29, recorded in FEAT-0045 under Decision record"]
goal: "In every project, the owner can ask the main session something at any time and get an answer quickly, because helpers do the long work in the background."
requirements: []
tasks: ["[[TASK-0241-One-Rule-Says-The-Main-Session-Hands-Over-Long-Work-And-Stays-Free]]", "[[TASK-0242-The-Close-Out-Check-Waits-While-A-Helper-Still-Runs]]", "[[TASK-0243-The-Main-Session-Is-Warned-When-It-Starts-Editing-Code-Itself]]"]
release: ""
acceptance_exception: ""
acceptance: "[[TST-0060-You-Get-An-Answer-Quickly-While-Helpers-Work]]"
design: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]", "[[REQ-0026]]", "[[REQ-0005]]", "[[ADR-0003]]", "[[ISS-0056]]", "[[ISS-0085]]", "[[ISS-0112]]"]
---

# You can talk to the main session at any time while helpers work

## Goal

The owner can ask the main session something at any time and get an answer quickly. The main session is the Claude Code session he types into. It answers, plans, hands work over and checks what comes back. Helpers (sub-agents running in the background) do the long work.

Today only a rule and a reminder ask for this. In 45 days, 125 of the 336 prompts that took over ten minutes started no helper at all.

## As requested

> [!note] Required — 2026-12-29, the first request
> Each project has a single main agent. It can be spoken to at any moment and hands the work to other agents. The idea was to be reviewed, with a proposal for supporting it.

> [!note] Decided — 2026-12-29, card d7b6114c82a5
> Step 1 of the proposal is built, and every project gets it at the next sync, with no trial week in a single project. This is faster; the accepted cost is that an error in the rule reaches every project.

On the same card it was decided that nothing is pushed or copied to other projects until the owner has seen the return times of FEAT-0045 in the cockpit. The full card is in [[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again|FEAT-0045]], "Decision record".

## Scope

The code goes in the template, `~/Dev/repos/project-os`.

1. [[TASK-0241-One-Rule-Says-The-Main-Session-Hands-Over-Long-Work-And-Stays-Free|TASK-0241]]: one rule in `LIFECYCLE.md`, and every text that gives another threshold follows it. The one-writer rule is part of it.
2. [[TASK-0242-The-Close-Out-Check-Waits-While-A-Helper-Still-Runs|TASK-0242]]: the close-out check (HC-006) lets the main session stop while a helper (a sub-agent, or a workflow of sub-agents) runs, and does its check afterwards.
3. [[TASK-0243-The-Main-Session-Is-Warned-When-It-Starts-Editing-Code-Itself|TASK-0243]]: a warning when the main session itself starts editing code.

**This feature ends at a local commit in project-os and in project-os-dev.** The sync to any repo, project-os-dev and the cockpit included, waits for the owner's go-ahead.

Out of scope: steps 2 and 3 of the proposal, a mode that refuses the edit, a mechanism for the one-writer rule, and Codex's hooks. Codex's hook input does not say whether a call came from a sub-agent.

## Decisions

**The rule lives in `LIFECYCLE.md`, "Execution".** Every session loads that file, and few open `ADAPTER.md`. `ADAPTER.md`, "Who does the work", keeps what is particular to Claude Code: which helper does which work.

**Two minutes replaces ten tool calls.** The decided limit is about time, because waiting time is what the user notices. A hook cannot know how long work will take, so two hooks count something else in its place: HC-013 counts 15 tool calls, and the new warning counts code edits. Those counts belong to the hooks and are not a second rule.

**A small edit is at most three edit calls to code files in one user turn, none holding more than 80 lines of text.** The 80 lines count old and new text together, so they allow about 40 changed lines. Both numbers are a first guess, and the first one is a setting.

**While a helper runs, the Stop hook does none of its checks, HC-007 included.** A helper may be halfway through a note, so the validator would report a fault that is about to disappear, and the main session would repair a file the helper is writing. The sync of `SNAPSHOT.yaml` waits too, because the helper may be writing that file. HC-007 runs on every other stop, so it runs at the stop after the last helper ends. Only a helper counts, a sub-agent or a workflow of sub-agents (changed 2026-12-29, after the plan): a shell command or an unknown kind of task does not, so a development server left running cannot switch the check off.

**One writer at a time is a rule only.** [[REQ-0005]] and [[ADR-0003]] say project-os does not coordinate agents, so a mechanism would first need that decision changed. The plan names what the hook input would make possible.

## Acceptance

1. `LIFECYCLE.md` states the hand-over rule, says that ending the turn there is not a pause, and stays under 1,000 words. No instruction, hook message or agent description says "ten tool calls".
2. `LIFECYCLE.md` says that one helper at a time writes files in a repository, that any number may read, and that the main session tells the user when a second writing job waits.
3. With a running helper in `background_tasks`, the Stop hook prints nothing, runs neither the sync nor the validator, and leaves the write marker in place. A running shell command or unknown task changes nothing. The next stop with no running helper validates, and blocks on an unfinished focus task as it does today.
4. The main session's fourth edit call to code files in one user turn brings one warning, and so does a single edit holding more than 80 lines. The edit goes through.
5. That warning never appears for a sub-agent's edit, for an exempt path, or with `PROJECT_OS_MAIN_EDITS=0`.
6. The owner's run of TST-0060 passes: he gets an answer quickly while helpers work.
7. One week after the rollout, the measurement below is repeated and its figures are written in this note.

## Measuring

The baseline comes from `measure/delegation.py` in this feature's folder. It reads the Claude Code transcripts on the owner's Mac and prints counts and project names only. The copy holds no secrets and no transcript text.

| 45 days up to 2026-12-29 | |
|---|---|
| Prompts | 1,660 |
| Prompts over ten minutes | 336 |
| Of those, with no helper | 125 (37%) |

A second run the same day gave 1,674, 339 and 125, because the transcripts had grown. The same script with a limit of two minutes gave 736 of 1,674 prompts (44%), 384 of them with no helper.

**Re-measure one week after the rollout.** The rollout is the day the sync reaches the projects, so the date is not known yet. Write it here when the sync runs. From this feature's folder, for the last seven days:

```bash
sed 's/45\*86400/7*86400/' measure/delegation.py | python3 -
sed 's/45\*86400/7*86400/; s/d>600/d>120/' measure/delegation.py | python3 -
```

In the first line of output, `turns` is prompts, `long` is prompts over the limit, and `long_ag` is those that started a helper. It works if clearly fewer than 44% of prompts take over two minutes, and if long prompts without a helper fall well below 37%.

Three limits of the script:

- It counts a finished helper's wake-up message as a prompt. There were 156 in the baseline. There will be more, which lowers the share of long prompts a little without any real change.
- Busy time includes waiting for the owner, for example on a permission prompt.
- A run over six hours is left out.

## Impact analysis

Checked: REQ-0005, REQ-0026, ADR-0003, ADR-0011, ISS-0056, ISS-0085, FEAT-0045, and HC-001, HC-006, HC-007, HC-008 and HC-013 in `HOOKS.md`.

- **Tension with [[REQ-0026]], solved in the draft.** `LIFECYCLE.md` holds 999 words of the 1,000 allowed. The draft in TASK-0241 has 998 with the new rule. It moves or merges text and drops no rule.
- **Change to HC-008.** Its hint tells the main session to keep reading the code while the `planner` works (TASK-0103). Under the new rule it ends its turn instead. TASK-0241 changes the hint and its test.
- **Change to HC-006 and HC-007.** `HOOKS.md` says the validation runs on every stop. It gets this one exception.
- **No conflict with [[ISS-0056]].** The marker is spent only when the check blocks, so waiting does not lose it.
- **No conflict with [[ADR-0011]].** Its ban on lasting warnings is about the validator's findings, not advice to an agent.
- **No conflict with FEAT-0045.** An estimate already stays open while a helper runs. The rule there now speaks of a job, not a turn, because the turn ends early.
- **Phase:** none, as for FEAT-0045. It needs no later phase's work.

No requirement is written: the lasting contracts are in `LIFECYCLE.md` and `HOOKS.md`.

## Risk scan

One trigger applies: a new optional setting, `PROJECT_OS_MAIN_EDITS`. It has a default and nothing requires it, so it needs no risk note. The new hook runs only on edits. No new dependency, credential or licence.

The hazard to watch is quality. In two of three benchmark runs the main session's note left something out, and the helper built what the note said. The rule therefore keeps the existing duty to read the diff and the test output before reporting.

**Existing risk notes.** Checked at close-out: none covers this. [[RISK-0003]] is about Codex's hooks and [[RISK-0006]] about the Claude Code plugin. Besides the setting, the change alters how every session behaves once synced: the main session ends its turn while helpers work, and may be warned about its own edits. The quality hazard above and TST-0060 are what watch for that.

## Known limits

- **A main session that runs a long command itself is still checked.** A shell command is not a helper, so a stop while it runs is blocked once on an unfinished focus task and then let through.
- **A code change made through the shell brings no warning**, for example with `sed`. The hook sees only the edit tools.
- **The warning is silent in the template repo itself**, because its code is under `tools/`, which is an exempt path.
- **A session under `/goal` may not become free.** The goal has its own checker, which can keep the turn going while a helper works.

## Verification

Built on 2026-12-29, committed in project-os `1da37df`, not pushed and not synced. Each task note has its Outcome. Every `tools/scripts/test-*.sh` and `test-*.py` passed, the plugin tests passed (56 of 56), `generate-adapters.py --check` and `validate-docs.sh` were clean. Not checked: a live Claude Code session with the new hooks, the owner's TST-0060 run, and the independent review.

## Links

- Plan: [[docs/features/main-session-stays-free/plan/PLAN|PLAN]]
- Tasks: [[TASK-0241-One-Rule-Says-The-Main-Session-Hands-Over-Long-Work-And-Stays-Free|TASK-0241]], [[TASK-0242-The-Close-Out-Check-Waits-While-A-Helper-Still-Runs|TASK-0242]], [[TASK-0243-The-Main-Session-Is-Warned-When-It-Starts-Editing-Code-Itself|TASK-0243]]
- Tests: [[TST-0057-The-Hand-Over-Rule-Is-Stated-Once|TST-0057]], [[TST-0058-The-Close-Out-Check-Lets-A-Stop-Through-While-A-Helper-Runs|TST-0058]], [[TST-0059-The-Main-Session-Is-Warned-At-Its-Fourth-Code-Edit|TST-0059]]
- Acceptance check: [[TST-0060-You-Get-An-Answer-Quickly-While-Helpers-Work|TST-0060]]
- Proposal: [[One-Main-Agent-Per-Project-2026-12-29]]
- Change note: [[CHG-20261229-You-Can-Talk-To-The-Main-Session-While-Helpers-Work]]
