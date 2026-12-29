---
type: "[[task]]"
id: TASK-0243
aliases: ["TASK-0243"]
title: "The main session is warned when it starts editing code itself"
status: done
phase: ""
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
parent: "[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"
effort: "M"
due: ""
depends: ["[[TASK-0241-One-Rule-Says-The-Main-Session-Hands-Over-Long-Work-And-Stays-Free]]"]
blocks: []
related: ["[[ISS-0056]]"]
tests: ["[[TST-0059-The-Main-Session-Is-Warned-At-Its-Fourth-Code-Edit]]"]
---

# The main session is warned when it starts editing code itself

A new hook, contract HC-015, tells the main session to hand the work over when its code edits stop being small. It never refuses an edit.

## Definition of Done

- [x] `hooks/main-edit-warning.sh` runs before `Write` and `Edit` (`PreToolUse`, the same matcher as HC-001). It returns `additionalContext` and no `permissionDecision`, so the edit goes through and the usual permission question is unchanged.
- [x] It says nothing for a call with `agent_id` in its input, which is a sub-agent's.
- [x] It counts only code files: a file in a project-os repo that is not on HC-001's exempt list. The list and the search for the file's repo move to `hooks/shared/code-path.sh`, which this hook and `document-first-gate.sh` both read. The gate decides as before in every tested case. If the shared file is missing, both hooks allow the edit.
- [x] It warns once per user turn (`prompt_id`): at the fourth edit call to code files, or at the first one holding more than 80 lines, old and new text together.
- [x] `PROJECT_OS_MAIN_EDITS` sets how many edit calls are small, 3 by default. `0` or a value that is not a number turns the whole warning off. A repo sets it in `.claude/settings.json` `env`.
- [x] The message says how many code edits this turn has made, and to hand the rest to a background `implementer` with the task note's path and end the turn. It says to carry on only if the change is nearly finished.
- [x] It fails open: input it cannot read, a missing tool or a state file it cannot write gives exit 0 with no output. It uses no Python.
- [x] The hook is in `hooks.json`, installed by `generate-adapters.py --install-hooks`, and executable in git.
- [x] `HOOKS.md` gains HC-015 and its ID range says so. `ADAPTER.md` gets a table row and names the setting.
- [x] `test-handover.sh` covers each point above, including a new user turn that starts the count again, and an edit made inside a Code Mode script. Each new guard was removed once and made a test fail. Every `test-*.sh` script passes.

## Notes

- In Code Mode one script can make many edits, and each reaches the hook with a `tool_use_id` starting `repl_`. HC-013 leaves those out because it counts requests to the model. This hook counts them, because it counts edits.
- To count lines, count the `\n` escapes in the raw input with a standard tool. Bash's own text replacement is slow on a large file; time the hook on a 1 MB `Write`.
- State is one small file per session in `${TMPDIR:-/tmp}`, as HC-013 keeps it. Calls that run at the same moment may lose a count, which is acceptable.
- The hook stays silent on the template's placeholder snapshot, as HC-001 does.
- The numbers 3 and 80 are a first guess. If the warning is often wrong in the first week, change them there.

## Outcome

Built on 2026-12-29, committed in project-os `1da37df`, not pushed and not synced. `test-handover.sh` passed with 153 assertions, and each new guard was removed once and made it fail. The moved gate gave the same answer as the committed one in 68 cases, 11 of them refusals.

- Lines are counted by `jq`, not by counting `\n` escapes in the raw input as the note above suggests: a source file holding a literal `\n` would be counted twice. A Write of just over 1 MB took about 0.1 seconds.
- An edit the document-first gate refuses is still counted, because both hooks run before the edit.
- `core.fileMode` is `false` in project-os, so the new hook was staged with `git add --chmod=+x` to record it as executable. It is the only staged file.
- `generate-adapters.py --install-hooks` was run in project-os, which added the hook to that repo's own `.claude/settings.json`.
- Not checked: a live session, so that Claude Code shows the `PreToolUse` text to the model is taken from its documentation and type declarations.
