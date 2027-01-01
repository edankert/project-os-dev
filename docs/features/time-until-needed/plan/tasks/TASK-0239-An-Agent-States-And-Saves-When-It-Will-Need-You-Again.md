---
type: "[[task]]"
id: TASK-0239
aliases: ["TASK-0239"]
title: "An agent states when it will need you again at the start of a long turn, and saves it with estimate.py"
status: done
phase: ""
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
parent: "[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"
effort: "M"
due: ""
depends: []
blocks: ["[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]"]
related: ["[[REQ-0026]]"]
tests: ["[[TST-0055-The-Estimate-Script-Saves-Revises-And-Finishes-A-Time]]"]
---

# An agent states and saves when it will need you again

Builds the script that saves an estimate, the rule that tells an agent to use it, and the file that defines the format. The contract is in [[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again|FEAT-0045]], "The file contract".

## Definition of Done

- [x] `tools/scripts/estimate.py --minutes 25 --range 15-40 [--item ID] [--may-need TEXT]` saves or revises the session's estimate and prints the one sentence the agent can say, with local clock times. The session comes from `CLAUDE_CODE_SESSION_ID` or `--session`; with neither it says so and writes nothing.
- [x] A revision keeps `started` and adds to `revisions`. An estimate after a finished one starts fresh.
- [x] `--finish` closes the estimate and appends the history line, once. `--segment` prints "back ~14:40", or "later than expected, was 14:40" past `latest`, or nothing. `--show` prints the estimate.
- [x] Writes are atomic, and the script creates `.project-os/` with its `.gitignore` when missing, as the other scripts do. The session id is made safe before it names a file.
- [x] `tools/instructions/ESTIMATES.md` holds the format, what "back" means, when to revise, and that only the main session estimates. It is listed where `TEST-RUNS.md` is listed: the template's `CLAUDE.md` and `tools/instructions/README.md`.
- [x] `LIFECYCLE.md`, "Execution", carries the rule in short and points to `ESTIMATES.md`: a turn expected to take over about five minutes starts by telling the user when they are needed again, as a clock time with a range, plus what might need them sooner, and saves it with `estimate.py`. The agent revises when a task finishes, when a long run starts, or when it will miss its range. It estimates its own speed, not a person's.
- [x] `test-word-budgets.sh` passes with its budgets unchanged, and the adapters are regenerated.
- [x] `tools/scripts/test-estimate.sh` covers each point above that the script does, including an unknown `version` and a damaged file. The other `test-*.sh` scripts pass.
- [x] A change note in this repo. Evidence: [[CHG-20261229-An-Agent-Says-When-It-Will-Need-You-Again]].

## Notes

- `LIFECYCLE.md` is at 999 words and the limit is "under 1,000". Every word the rule needs has to be cut elsewhere in the file, without dropping a rule (REQ-0026).
- Nothing learns from `history.jsonl` yet.

## Decided after this note was written

- When an agent ends its turn with something only the owner can answer while helpers still run, it first runs `estimate.py --finish`, because he is needed now.
- A session in a second git worktree shows no estimate in this version.
- Only the main session estimates, never a sub-agent.

## Outcome

Built in the template: `tools/scripts/estimate.py`, `tools/scripts/test-estimate.sh` (56 assertions), `tools/instructions/ESTIMATES.md` and the rule in `LIFECYCLE.md` (999 words). The other `test-*.sh` scripts pass. Committed in project-os `ff8b5ab` on 2026-12-29, not pushed.

- In a second git worktree the script saves nothing and says so; a submodule is not treated as one.
- A revision keeps `item` and `may_need` when the option is left out; an empty value clears it.
- The file carries one key beyond the contract, `first`, so the history can report the first estimate. Readers ignore unknown keys.
