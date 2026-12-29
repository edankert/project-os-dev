---
type: "[[task]]"
id: TASK-0245
aliases: ["TASK-0245"]
title: "The agent is reminded to revise its estimate when a task or a helper finishes"
status: done
phase: ""
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["Edwin, 2026-12-29: 'build the time bar with a soft end and the reminder'"]
parent: "[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"
effort: "S"
due: ""
depends: ["[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]"]
blocks: []
related: ["[[project-os-cockpit#TASK-0855-Both-Cards-Draw-The-Estimate-As-A-Time-Bar-With-A-Soft-End]]"]
tests: ["[[TST-0061-The-Agent-Is-Reminded-To-Revise-Its-Estimate-When-Work-Finishes]]"]
---

# The agent is reminded to revise its estimate

The cockpit is getting a bar that shows how far along a job is. The bar is only as good as the estimate behind it. On 2026-12-29 a job of 65 minutes revised its time once, five minutes in, although several tasks and helpers finished after that. `ESTIMATES.md` already says to revise when a task finishes; nothing reminds the agent.

> [!quote] Edwin, 2026-12-29
> build the time bar with a soft end and the reminder

## Definition of Done

- [x] When a background helper finishes and the main session has an open estimate, the main session gets a reminder: revise the time with `estimate.py`, or say that the old one still holds. The reminder names the saved time and how long ago it was last saved.
- [x] The main session gets the same reminder when it sets a task note to `done` itself.
- [x] No reminder without an open estimate, for a sub-agent's own calls, or when the estimate was saved in the last two minutes. An ordinary prompt from the person brings none either.
- [x] It never refuses or delays a call, and anything unexpected gives no output. An environment variable turns it off, as for the other reminders.
- [x] It is stated once, in `HOOKS.md`, with the reason; `ESTIMATES.md` and `ADAPTER.md` point to it. The word budgets hold without being raised.
- [x] A live check in a scratch repo shows that the reminder arrives when a real background helper finishes. If that cannot be shown, this note says so and the box stays open.
- [x] Tests cover each line above, and each guard was removed once to see a test fail.
- [x] Committed in project-os (`b9a5583`). **Not pushed and not synced to any repo**, project-os-dev and the cockpit included: Edwin first looks at the return times in the cockpit (FEAT-0045, "Decision record").

## Notes

- A finished helper reaches the main session as a new prompt that holds `<task-notification>`, and the UserPromptSubmit hooks run for it (seen in the main session on 2026-12-29, 13:59). A sub-agent's own PostToolUse hooks speak to the sub-agent, so a helper that sets a task to `done` is covered by the first box, not the second.
- An edit made through the shell is not seen. That is an accepted limit.
- Correcting an estimate from past jobs is still out of scope.

## Outcome

The main session is now reminded to revise its open estimate when a background helper finishes and when it sets a task note to `done`. It is built in project-os and not committed; the last box stays open for the close-out.

- The hook is new: `tools/adapters/claude-code/hooks/estimate-reminder.sh`, contract HC-016 in `HOOKS.md`, with its own off switch `PROJECT_OS_ESTIMATE_REMINDER=0`. It recognises the two events. `estimate.py --remind` reads the saved file and words the sentence, so the file still has one reader.
- "Helper" means a sub-agent or a workflow, as HC-006 defines it. A finished background shell command and a monitor's event bring no reminder.
- The reminder is also quiet for two minutes after it last spoke, so helpers that finish seconds apart are answered once. It keeps that time in `.project-os/estimates/<session id>.reminded`.
- Live, 2026-12-29, Claude Code 2.1.358, headless sessions in scratch folders with Haiku and Sonnet: the reminder reached the main session when a real background helper finished, both after the turn had ended and in the middle of a turn. The helper's own transcript had none, although the helper itself set a task note to `done`. A task set to `done` by the main session brought it too.
- Not shown live: a Code Mode session, because `claude -p` did not start one; an interactive terminal; a finished workflow (tested from a made-up notification only). A call from a Code Mode script may report no patch, so an `Edit` is then judged by its old and new text, and a whole-file `Write` brings no reminder.
- The template's `core.fileMode` is `false`, so the commit must set the hook's executable bit with `git update-index --chmod=+x`.

Test runs on 2026-12-29, all with 0 failures: `test-handover.sh` 201 assertions, `test-hooks.sh` 138, `test-estimate.sh` 86, `test-word-budgets.sh` 3, `test-writing-rules.sh` 7, `test-drift-checks.sh` 10, `test-codex-adapter.sh` 16 tests, plugin tests 70 pass, `generate-adapters.py --check` 75 artifacts current.
