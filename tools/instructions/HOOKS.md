---
type: instruction
id: INSTR-HOOKS
status: active
owner: group:maintainers
created: 2026-03-08
updated: 2026-11-21
tags: [instructions, hooks]
---

# Hook contracts (tool-agnostic)

These contracts define the checks every project-os workflow must perform at key lifecycle points, independent of which LLM tool drives the session. Each contract states the trigger, the project-os rule it enforces, the check logic, and the failure behavior; `../adapters/<tool>/ADAPTER.md` documents how a given tool implements it. The Claude Code and Codex adapters implement the first eight as session hooks (`../adapters/claude-code/hooks/` and `../adapters/codex/hooks/`). Their tool payloads and support differ, as each adapter documents. The generic path uses `AGENTS.md` instructions plus `tools/agents/*.sh`; pre-commit and CI remain the backstop.

Contract IDs are `HC-001`..`HC-016`. (Earlier revisions of this file used `CHC-00x` codes; the mapping is at the end for downstream docs that still cite them.)

## HC-001: Document-first gate

- Trigger: before functional code changes.
- Rule: `LIFECYCLE.md` — "Preflight (must happen before code changes)" and "Mandatory Automated Documentation".
- Check logic:
  - `SNAPSHOT.yaml` has an active `focus.task` or `focus.issue` covering the work. Exempt paths, stated once here and cited by both implementations: `docs/`, `tools/`, `.claude/`, `.codex/`, `.agents/`, `.cursor/`, `.github/`, `SNAPSHOT.yaml`, `CLAUDE.md`, `CONTEXT.md`, `README.md`, `AGENTS.md`, `LLM_BRIEF.md`, and the lint and sync configs (`.prettierrc`, `.markdownlint*`, `.yamllint*`, `.gitignore`, `.project-os-sync`).
  - Code changes have a `docs/changes/CHG-*.md` note when required.
  - Change notes have no pending documentation-coverage entries.
- Implementations: Claude Code `hooks/document-first-gate.sh` (blocking PreToolUse); Codex `hooks/dispatch.py` (blocking on recognized code edits) plus `bash tools/agents/start-change.sh "<short title>"` and `bash tools/agents/check-docs-first.sh`; generic uses the scripts.
- The target file's repo governs the edit. A file outside every project-os repo is not gated: when the walk up from the target finds no `SNAPSHOT.yaml`, only a relative path or a path under the session repo falls back to the session repo's focus; any other path is allowed (project-os-dev ISS-0003).
- On failure: block the code edit (or close-out) until the documentation state is explicit.

## HC-002: Startup orientation

- Trigger: session start or before selecting work.
- Rule: `LIFECYCLE.md` — "Preflight", step 2 (orchestration check); `SNAPSHOT.md` — "Update rules (agent behavior)".
- Check logic:
  - Print the part of `SNAPSHOT.yaml` a session needs, from `tools/scripts/snapshot-slice.py`: each focus item with its status and note path, the focus note cut to 400 characters, `metrics.counts`, and every in-flight item (task or feature at `doing`/`review`, issue at `open`/`triage`, phase at `active`) as ID, status and note path. Titles are left out. The output stays under 6,000 characters (about 1,500 tokens); items past that are counted, not listed. It ends by telling the agent to open the notes the working item links before changing anything, and names `tools/scripts/snapshot-query.py` for looking up any other item: it reads either YAML style the same way and falls back to the note (project-os-dev TASK-0081). Reason: agents followed the instruction to read the whole file in 5 of 260 sessions (project-os-dev ISS-0031), and the file reaches 400 KB.
  - Name any missing contract file (`AGENTS.md`, `CONTEXT.md`, `docs/INDEX.md`).
  - Fail open: when the slice prints nothing (no `python3`, no script, an unreadable snapshot), print the old reminder to read `SNAPSHOT.yaml`.
  - `bootstrap.sh` also shows the branch, head and working tree.
  - End with one line per CI workflow whose latest run on the branch failed or is still running, from `tools/scripts/ci-status.py --session-line`: the workflow, the commit, how long ago, the failing test IDs and the run's URL (project-os-dev FEAT-0042). It reuses a result younger than five minutes, gives GitHub a few seconds at most, and prints nothing when it cannot ask: no `gh`, no network, no login, or an `origin` not on GitHub. The line keeps showing until a later run of that workflow is green; no issue note is created for it.
- Implementations: Claude Code `hooks/snapshot-freshness.sh` (SessionStart); Codex `hooks/dispatch.py` (SessionStart) and `bash tools/agents/bootstrap.sh`; generic uses bootstrap. All three call the same script.
- Test: `bash tools/scripts/test-hooks.sh` (the Claude Code hook and `bootstrap.sh`), `python3 tools/scripts/test-codex-adapter.py` (Codex), and `bash tools/scripts/test-ci-status.sh` (the CI line).
- On failure: stop and fix missing required files before implementation.

## HC-003: Verification gate

- Trigger: before marking a task `done`, issue `fixed`, or feature `done`. A requirement is never test-gated (`STATUSES.md` `[[requirement]]`), so `implemented` is not a trigger.
- Rule: `QUALITY.md` — "Verification gating (tests)".
- Check logic:
  - Find linked `TST-*` IDs from the snapshot and note frontmatter.
  - Confirm every required test is `status: passing`.
- **Two tests are not required tests.** Stated here because two programs enforce this gate and both must read the same list:
  - a test carrying `command:` — it records no verdict and CI is the verdict (`STATUSES.md` `[[test]]`, ADR-0025). Checked first: an acceptance check that gains a `command:` is automated (`TESTING.md`, "When to create", rule 3).
  - a test at `level: acceptance` — it rests at `active` and its verdict is a release-ledger event (`STATUSES.md` `[[test]]`, ADR-0037). Whether it is *settled* is the validator's `VERIFY-ACCEPTANCE`; the hook reads frontmatter and cannot see the ledger, so it does not check settledness.
- A `verification_waiver:` requires `waiver_expires: YYYY-MM-DD` in both implementations; an open-ended waiver is a rule deletion written in the passive voice (ADR-0010).
- On failure: block the terminal status transition unless a `verification_waiver` is recorded (`QUALITY.md`, "Verification gating").
- Enforcement: this gate must be mechanical, not advisory. The Claude Code and Codex adapters implement it as a blocking PreToolUse hook for confirmed failing tests (`../adapters/claude-code/hooks/verification-gate.py`, `../adapters/codex/hooks/dispatch.py`); other adapters must run `tools/scripts/validate-docs.sh` before close-out and at pre-commit/CI. Both use the exemptions and waiver rule above. Codex emits an advisory for missing test links because its PreToolUse `ask` decision is unsupported. They still differ in reach: the validator gates on the reverse `covers:` index and the hook on the subject's `tests:`, so the validator sees links the hook does not (project-os-dev ISS-0051, follow-up).

## HC-004: Phase alignment

- Trigger: before starting or transitioning a task to `doing`.
- Rule: `LIFECYCLE.md` — "Phase alignment (optional gating)".
- Check logic:
  - Read `focus.phase` from `SNAPSHOT.yaml` and the task or parent feature `phase`.
  - If both phases are set and the task belongs to a future phase, flag the mismatch.
- Implementations: Claude Code `hooks/phase-alignment.sh` and Codex `hooks/dispatch.py` (PostToolUse advisory).
- On failure: warn. Whether the task runs ahead of its phase is the user's decision (`LIFECYCLE.md`, "When to pause for the user").

## HC-005: Risk-scan trigger

- Trigger: a changed path matching the risk-scan trigger list.
- Rule: `LIFECYCLE.md` — "Risk scan triggers" (the list); `../skills/risk-scan/SKILL.md`.
- Check logic: match the changed path against the risk-scan trigger list in `LIFECYCLE.md`; when it matches, a `RISK-*` note must be created or updated per `../skills/risk-scan/SKILL.md`.
- Implementations: Claude Code `hooks/risk-scan-trigger.sh` and Codex `hooks/dispatch.py` (PostToolUse advisory for identifiable paths).
- On failure: warn; close-out (HC-006) verifies the `RISK-*` note exists when hazards changed.

## HC-006: Close-out check

- Trigger: a stop that follows a write. The two halves differ on purpose: the HC-007 validation below runs on **every** stop, because a broken docs invariant is a failure and not a reminder; the focus half runs only when the session has written a file since its last block.
- The one exception: while a helper is still running, the Stop hook does none of this. It runs no snapshot sync, no HC-007 validation and no focus check, lets the stop through and leaves the write marker in place. A helper is a sub-agent, or a workflow of sub-agents: an entry of the Stop input's `background_tasks` with `type` `subagent` or `workflow` whose `status` is not `completed`, `failed`, `killed`, `stopped` or `cancelled`. A shell command, or a kind of task the hook does not know, is not a helper, so a development server left running does not switch the check off. A missing list or a missing `jq` means nothing is running. Reason: the rule in `LIFECYCLE.md`, "Execution", has the main session end its turn while helpers work, and a helper may be halfway through a note or writing `SNAPSHOT.yaml`. The first stop after the last helper ends does the whole check.
- Rule: `LIFECYCLE.md` — "Close-out (must happen after work)"; `QUALITY.md` — "Minimum close-out for any implemented task".
- The block names two actions: if the work is complete, set the status and clear focus now; if stopping mid-flight for the user, write the handoff into the task note (`HANDOFF.md`, "Before stopping work") and stop. The loop guard lets that second stop through.
- For a focus task, the block also quotes up to five unticked boxes from the task note's `## Definition of Done` and `## Steps` sections and counts the rest, or says that every box is ticked. Boxes inside a fenced code block are not counted, and an empty box is named as one. A focus task with no snapshot item is found by its note's filename (`<ID>-*.md` under `docs/`). When the note cannot be found, or has neither section, the block is the plain one. Reason: the Opus 5.5 prompting guide's pattern for a turn that ends with work open is to reply by naming what is open (project-os-dev TASK-0157).
- The hook allows one automatic continuation, where that guide allows two or three. A second block would catch the handoff write that the first one asks for.
- Check logic:
  - Snapshot and note statuses agree.
  - `focus` is cleared or moved to the next active item.
  - Metrics and relationships are updated.
  - Required `CHG-*` and `RISK-*` notes exist when behavior, paths, contracts, or hazards changed.
- The write test: a `PostToolUse` hook records the session's first write; the Stop hook consumes that record when it blocks, so the reminder arrives once per burst of work rather than once per turn. `focus` is durable project state and says nothing about what a turn did, so reading it alone charged a forced continuation to every stop, questions included, in any repo whose focus item was parked (project-os-dev ISS-0056). Every path that cannot answer the question — no session identifier in the payload, no recorder on disk — blocks, because a check that disables itself when its input is missing is worse than one that nags. A file changed from the shell (`sed -i`, a script) leaves the same marker in Claude Code: the project-os plugin compares the working tree at the start and the end of each main-loop turn and writes the marker when it changed (project-os-dev TASK-0200). Codex has no equivalent, so there a session that writes only through the shell is not reminded; ISS-0056 holds the alternatives that were weighed.
- Implementations: Claude Code `hooks/close-out-check.sh` (blocking Stop hook, also runs HC-007) with `hooks/session-touch.sh` (`PostToolUse`) and the project-os plugin (`plugin/hooks/register.ts`, `classic.Stop`, for shell writes) as its recorders; Codex `hooks/dispatch.py` uses the same event pattern and a per-session marker for recognized edits. Tools without a per-session identifier implement the focus half unconditionally.
- On failure: complete the missing close-out work before stopping.

## HC-007: Mechanical docs validation

- Trigger: before final response after implementation work, at git pre-commit, and in CI. The Claude Code Stop hook skips it, and the snapshot sync, while a helper is still running (HC-006 above says why and what counts as one).
- Rule: `QUALITY.md` — "Documentation Fidelity" (mechanical enforcement).
- Entrypoint: `bash tools/scripts/validate-docs.sh` (install the git hook once with `bash tools/scripts/install-git-hooks.sh`).
- Order: the pre-commit hook and both Stop hooks run `sync-snapshot.py` first, so a counter or status a note just changed is not reported as drift the next commit would fix (ADR-0009; project-os-dev ISS-0090). The sync writes SNAPSHOT.yaml only when a derived field is out of date, and leaves it alone if another writer changed it meanwhile.
- Output: the last line of `validate-docs.sh` is the verdict for every step it ran, such as `validate-docs: FAIL (notes: OK; release test procedures: FAIL)`; procedure problems start with `ERROR [RELEASE-TEST]` (project-os-dev ISS-0089). Read the exit status or that line, not the first `validate-docs` line.
- Check logic (deterministic, exit non-zero on violation):
  - Every `items.*` entry's `file` exists and its frontmatter id/status/type agree with the snapshot.
  - Status values are within the allowed taxonomy (`STATUSES.md`).
  - No allocated ID exceeds its `counters` value.
  - Every ID referenced from snapshot relationship fields or active-note frontmatter resolves to a snapshot item or note.
  - No terminal status without passing linked tests (or a recorded `verification_waiver`).
  - `metrics.counts` values match the computed counts (`--fix-metrics` rewrites them).
- On failure: fix the drift before stopping/committing. Rationale and the three enforcement layers: `QUALITY.md`, "Documentation Fidelity".

## HC-008: Delegation hint

- Trigger: prompt submission (before the agent begins work).
- Rule: `LIFECYCLE.md` — "Preflight (must happen before code changes)" and "Close-out"; `QUALITY.md` — "Independent review (clean-context)", which states once what makes a review independent.
- Check logic:
  - Read `focus.task`/`focus.issue`/`focus.feature` and `focus.phase` from `SNAPSHOT.yaml`, resolve the item's status, and state all three.
  - Say who writes the note: a single issue or task gets its note in the main loop; a multi-item scaffold or an ambiguous ask goes to the `planner` subagent in the background, with the user's prompt verbatim and one sentence on what the result enables, and the turn ends. The documentation requirement itself does not change.
  - Name the `independent-reviewer` subagent only in review states.
  - In the execution state (`doing`, `active`), state the hand-over rule (`LIFECYCLE.md`, "Execution") and name the three execution subagents: `implementer` for code, `closer` for close-out and `scout` for bulk reading, with the note's path (`../adapters/claude-code/ADAPTER.md`, "Delegation and model pins", "Who does the work"). A small change is done in the main loop, and what comes back is checked there.
  - Stay within 3 lines and 600 characters (asserted by `tools/scripts/test-hooks.sh`), so the hint never grows into the SessionStart slice. Stay silent on a template placeholder snapshot (`template.replace_me: true`) or when no snapshot exists.
- Implementations: Claude Code `hooks/model-routing-hint.sh` (advisory UserPromptSubmit) plus the model-pinned subagents generated by `tools/scripts/generate-adapters.py`. The script keeps its filename so existing `.claude/settings.json` files keep resolving. Codex uses `hooks/dispatch.py` for the hint and generated `.codex/agents/*.toml` profiles without model pins. Tools without subagents implement this as instructions only.
- On failure: none. The hint informs; the harness routes (project-os-dev ADR-0003). It does not and cannot change a session's model.

## HC-009: Test commands run before the push; CI runs the suite once

- Trigger: at git pre-push, and in CI.
- Rule: `QUALITY.md` — an executable test records no verdict; the run is the verdict (project-os-dev ADR-0025).
- Entrypoint: `python3 tools/scripts/run-tests.py --pre-push` at pre-push; `run-tests.py --ci` in CI. Install with `bash tools/scripts/install-git-hooks.sh`.
- Check logic:
  1. Notes sharing a `command:` run it once and share the outcome.
  2. `--ci` runs the repo's `ci.suite_command` from `SNAPSHOT.yaml` once, when one is declared, and every command when none is.
  3. The pre-push hook's run (`--pre-push`) runs the repo's `prepush.suite_commands` from `SNAPSHOT.yaml` when it declares them, and every note's command when it does not. It skips a note whose `needs:` meet `prepush.skip_needs` (`[network]` by default), and stops at a budget, `prepush.budget_minutes` or `PROJECT_OS_PREPUSH_BUDGET`, 15 minutes by default. It refuses the push only when a command it ran ended `failing`. What it skipped, what the budget cut and what was unrunnable are printed, and CI runs them (project-os-dev FEAT-0043). your-trainer's pre-push of 2026-10-22 ran 132 commands for 2.5 hours, and was refused for a simulator crash and an unpublished website.
  4. A note at `status: retired` is not run, even under `--filter`. Its subject is gone, and its command often names a file deleted with it (project-os-dev ISS-0105).
  5. While it runs, the runner rewrites `.project-os/runs/latest.json` and keeps each command's whole output in its own log, so `tools/scripts/test-status.py`, the status line and the cockpit can show how far it has got. The formats are in `TEST-RUNS.md`. It never writes to a note.
  6. Each command runs in a process group of its own. A command that runs out of time has its whole group stopped, TERM and then KILL, so nothing it started outlives the runner; stopping the runner stops the running command the same way (project-os-dev TASK-0212).
  7. A command that exits 75 (`EX_TEMPFAIL`) is unrunnable in every run: its environment was not usable, so no test ran. `tools/scripts/env-guard.py` wraps a command and turns a known simulator or emulator failure into 75 (`TESTING.md`, "Automated tests").
  8. When the tests pass, the pre-push hook tells the agent to run `python3 tools/scripts/ci-status.py --wait` after the push, which waits for CI's runs on that commit and reports them.
- Why the split: a repo's test notes carry filtered commands, and a filtered command is a subset of the suite. your-health has 26 notes running the same Gradle task with different `--tests` filters; one by one on a cold runner that is about 45 minutes a push for an answer one suite run already gives. The suite is the covering command, so CI runs that and keeps the non-bypassable verdict; the filtered commands run where the toolchain is already warm.
- Failure behaviour: pre-push exits non-zero and the push does not happen, only when the commit fails the docs checks or a command it ran failed. The hook first runs `validate-docs.sh --as-committed`, the docs checks CI runs, on the commit and not the working tree (project-os-dev TASK-0226). `--no-verify` skips the hook, and `PROJECT_OS_SKIP_PREPUSH=1` skips the tests but not the docs checks, without skipping the rest — both leave CI's suite run in place, which is the point of keeping one there.
- A repo that declares no `ci.suite_command` is unaffected: CI runs every command exactly as before.
- Test: `bash tools/scripts/test-verdict-model.sh`, `bash tools/scripts/test-run-progress.sh` and `bash tools/scripts/test-prepush.sh`.

## HC-010: Review budget

- Trigger: every tool call made by the `independent-reviewer` subagent, before and after it runs.
- Rule: `QUALITY.md`, "One review per feature, sized to its diff"; the budget itself is stated in `../skills/independent-review/SKILL.md`.
- Check logic:
  1. Ignore every call whose hook input does not carry `agent_type: independent-reviewer` and an `agent_id`. The shell wrapper returns before starting Python for them, because it runs on every tool call of every session.
  2. Count calls per `agent_id`. The budget is the one `../skills/independent-review/SKILL.md` states, and drops to the round-two budget once the reviewer **reads** a round-two packet (a `file_path` matching `review-packet-<FEAT>-r2`). Only a read announces round two: matching the whole tool input demoted a round-one reviewer whose command merely mentioned such a path. `PROJECT_OS_REVIEW_BUDGET` and `PROJECT_OS_REVIEW_BUDGET_ROUND2` override the numbers per repo.
  3. After every call within the budget, add a one-line running count (`Review budget: call 12 of 40.`), after the Opus 5.5 prompting guide's elapsed-against-budget line (project-os-dev TASK-0160). Near the end of the budget, the warning below replaces it for that call.
  4. Near the end of the budget, add context saying how many calls are left. The warning point is derived, not configured: `budget - max(3, budget // 10)`. It was a fixed call 30 until measured reviews all stopped near 34, because a warning to finish up becomes the real limit.
  5. Past the budget, deny the call with an instruction to write the report and mark unfinished claims *not checked*. Edits to notes under `docs/` are still allowed for 10 more calls, so the verdict can be recorded. **The call that returns the report is never denied**, with no grace limit: denying it told the reviewer to report and refused the only way to deliver it.
- Implementations: Claude Code `hooks/review-budget.sh` with `hooks/review-budget.py`, registered for `PreToolUse` and `PostToolUse` with no matcher. Codex has no equivalent: its hook input does not name the subagent, so there the budget is the skill's instruction only.
- On failure: fail open. A broken budget must not block anyone's work; the skill's stated budget still applies.
- Why a hook and not `maxTurns`: a subagent that reaches `maxTurns` stops without writing a report. A denied tool call is a message the reviewer reads, and the report it then writes is the review. `maxTurns: 100` stays in the agent file as a backstop.
- Test: `bash tools/scripts/test-review-budget.sh`.

## HC-011: The session runs on the pinned model

- Trigger: the start of a session and of each main-loop turn, and the first request's context.
- Rule: `../adapters/claude-code/ADAPTER.md`, "Delegation and model pins": the session model is the `model` pinned in `.claude/settings.json`, unless the person chose another for the terminal with `ANTHROPIC_MODEL`. A resumed session keeps the model its transcript was saved with, whatever the pin says, so nothing else notices.
- Check logic:
  1. Read `model` from the repo's `.claude/settings.json`. No pin, or a file that cannot be read: nothing to check.
  2. Compare it with the session's model in one spelling: lower case, no `claude-` prefix, no date or context suffix. A pin naming only a family (`opus`) is honoured by any model of that family.
  3. When `ANTHROPIC_MODEL` is set and the session runs that model, compared the same way, there is no warning. Claude Code ranks that variable above the pin, and the cockpit sets it for its terminals (project-os-cockpit FEAT-0187). A session that has moved off that model, for example with `/model`, is warned as before.
  4. Otherwise, when they differ, draw one row above the project line in the theme's `warning` colour: "This session runs <model>; this repo pins <pin> (.claude/settings.json). Switch with /model, or start a new session." The row goes away when the model changes to the pin.
  5. Add the same sentence to the model's context, so a session where nothing is drawn (VS Code, `claude -p`) still records it.
- Implementations: Claude Code, the project-os plugin (`plugin/hooks/register.ts`). Codex: none, its profiles carry no pin.
- On failure: warn only. A session on the wrong model is not stopped.
- Test: `claude plugin test tools/adapters/claude-code/plugin`.

## HC-012: The project line

- Trigger: the band above the Claude Code prompt is drawn.
- Rule: `LIFECYCLE.md` "Source of truth": `SNAPSHOT.yaml` and the notes say where the project stands. The line shows it without spending tokens, because the model never reads it.
- Check logic:
  1. The facts are read in the background at session start, and again after a turn that changed `SNAPSHOT.yaml` or `docs/`, never while drawing: the focus item, its status and phase, and what kind of work it is from `hooks/model-routing-hint.sh` (HC-008); the error and REVIEW-STALE counts from one run of `tools/scripts/validate-docs.sh`.
  2. A fact that has not been read yet, or whose script failed, is left out. A count of zero is shown only when the validator ran to its verdict line and counted zero. With no focus item the line says "no focus item".
  3. The line starts with what `tools/scripts/estimate.py --segment` prints for the session, when it prints anything: when the person is needed again (`ESTIMATES.md`). It is read in the background, at session start, at turn start, after a tool call and after the turn ends, and every three seconds while the text changes as the clock moves, which is any text but `overdue, was …`.
  4. When the main session's turn ends, and after the other Stop hooks have answered, the plugin runs `estimate.py --finish`, unless the Stop input's `background_tasks` lists a task that is still running or a hook kept the turn going (it blocked the stop, or added context). A Stop input with no `background_tasks` has none running. The call has a ten-second limit, and a failure changes nothing. A turn the person stopped gets no Stop, so the plugin finishes its estimate at the turn's end with `--stopped`. While a main turn runs it also times the waits for the person and saves them with `estimate.py --watch`, for the history (`ESTIMATES.md`, "What the plugin watches"); each call has the same limit. `PROJECT_OS_NO_LINE` turns off the drawing only.
  5. Another plugin may add its facts to the end of the line, by the rules in `../adapters/claude-code/ADAPTER.md`, "The project line".
- Implementations: Claude Code, the project-os plugin (`plugin/hooks/register.ts`). Codex: none; the session-start orientation (HC-002) remains the text equivalent.
- On failure: the line is left out. Nothing blocks.
- Test: `claude plugin test tools/adapters/claude-code/plugin`.

## HC-013: The hand-over reminder

- Trigger: every tool call the main session makes, after it runs. In Code Mode the model sends one script and the script makes the calls; the script counts as one call and the calls inside it are not counted.
- Rule: `LIFECYCLE.md`, "Execution"; which helper does which work is in `../adapters/claude-code/ADAPTER.md`, "Delegation and model pins". The rule's limit is a time, which a hook cannot measure, so this hook's 15 tool calls stand in for it. In the 2026-11-20 benchmark run that set the first hand-over rule, the session handed over only the close-out and kept the programming, so the rule alone was not enough.
- Check logic:
  1. Ignore a call whose hook input contains `"agent_id"`: it is a subagent's own call. A rare false match only loses a count.
  2. Ignore a call whose `tool_use_id` starts `repl_`: a Code Mode script made it, and the script itself is counted once, as tool `REPL`. What costs money is each request to the model, and a script is one request. Measured 2026-11-20 with these calls counted: one script that read 130 notes brought the reminder 14 times in 90 seconds.
  3. Ignore a call whose `tool_name` is `Agent` or `Task` (the older name). A hand-over is what the reminder asks for, so it is not counted. Ignore `Poll` too: it only waits for a script's output.
  4. Ignore input with no readable `session_id` or `prompt_id`. Claude Code gives `prompt_id` one value per user turn.
  5. Count calls per session in one small state file in `${TMPDIR:-/tmp}`, holding the current `prompt_id` and its count. A new `prompt_id` starts again at 1. The session id is sanitised before it names the file.
  6. At call N, and again every 2N calls after it, add context: the count so far, and that implementation, close-out or bulk reading left in the turn goes to `implementer`, `closer` or `scout` with the note's path, run in the background, and that the turn then ends. With N=15 it speaks at calls 15, 45 and 75. Otherwise it prints nothing.
  7. When it speaks and the session has no open estimate (no `.project-os/estimates/<session id>.json` with `"finished": null` under `CLAUDE_PROJECT_DIR`), the same context also names `tools/scripts/estimate.py` (`ESTIMATES.md`). Not in a second git worktree, which shows no estimate.
  8. `PROJECT_OS_HANDOVER_AFTER` sets N, 15 by default. `0` or a value that is not a number turns the reminder off; a repo sets it in `.claude/settings.json` `env`.
- Implementations: Claude Code `hooks/handover-reminder.sh`, registered for `PostToolUse` with no matcher. It runs after every tool call of every session, so it is plain bash, with no Python and no jq. Codex has no equivalent: its hook input does not say whether a call came from a subagent, so there the rule is the instruction only.
- On failure: fail open. Anything unexpected exits 0 with no output.
- Test: `bash tools/scripts/test-handover.sh`.

## HC-014: A hand-over runs on the model the routing table names

- Trigger: before a hand-over, a call to the `Agent` tool (`Task` in older Claude Code versions).
- Rule: `../adapters/claude-code/ADAPTER.md`, "Delegation and model pins". Each generated subagent's file pins a model, and `.claude/project-os-routing.json` (the routing table) says which model each one runs on for each main-session model family. Both are written by `tools/scripts/generate-adapters.py`. The table's cell applies when the main session's family has a row; the file's pin applies otherwise. A `model` passed on the call wins over the file, so without this check a caller could undo either without anyone deciding to.
- Check logic:
  1. Read `tool_input.subagent_type` and `tool_input.model`. Allow when the type is missing or is not a plain name (`^[A-Za-z0-9_-]+$`).
  2. Read `$CLAUDE_PROJECT_DIR/.claude/agents/<type>.md`. Allow when it does not exist or its frontmatter has no `model:`.
  3. Learn the main session's model, which the hook input does not carry. First the transcript (`transcript_path`): the newest `api-request` record whose `querySource` is `repl_main_thread` (an interactive session) or `sdk` (`claude -p`), from its `params.model`. Only the end of the file is read, at most 8 MiB. Claude Code writes that record before the request's response, so it is there at the first hand-over of a session. With no such record, the newest main-thread assistant message's `message.model`, skipping `<synthetic>`. Then `ANTHROPIC_MODEL`. Then `"model"` in `.claude/settings.local.json`, `.claude/settings.json`, `~/.claude/settings.json`. Else the main model is unknown. A call made by a subagent (`agent_id` in the input) does not use the table.
  4. Look up the table's row for the main model's family (`fable`, `opus`) and this agent's cell. No table, no row or no cell: the file's pin applies, as before the table.
  5. No `model` on the call, and the cell names another model than the pin: allow, with `updatedInput` holding the whole `tool_input` plus `model` set to the cell's family name. The Agent tool accepts only `sonnet`, `opus`, `haiku` or `fable`; a full ID such as `claude-sonnet-5-5` fails its schema check and the hand-over is refused (checked on Claude Code 2.1.330). Claude Code picks the version that family runs. Answering `allow` also skips the permission question Claude Code might ask for that one hand-over. That is accepted: the hook rewrites only a hand-over to a generated agent whose file pins a model.
  6. A `model` on the call that names the model that applies: allow. Models compare as HC-011 compares: lower case, no `claude-` prefix, no date or context suffix, and a bare family such as `opus` matches any model of that family.
  7. Any other `model` on the call: deny, name the model that applies and where it is set, and say to make the call again without `model`.
- Implementations: Claude Code `hooks/agent-model-pin.sh` with `hooks/agent-model-pin.py`, registered for `PreToolUse` with the matcher `Agent|Task`. It runs on hand-overs only, so it may start Python. Codex has no equivalent: its profiles carry no model pin and its hook input names no per-call model.
- On failure: fail open. A missing Python or unexpected input allows the call unchanged. A transcript or settings file that cannot be read is skipped for the next source, and a routing table that cannot be read leaves the file's pin in charge.
- Test: `bash tools/scripts/test-handover.sh`.

## HC-015: The main session's own code edits

- Trigger: before a `Write` or `Edit` call.
- Rule: `LIFECYCLE.md`, "Execution". The rule's limit is a time, which a hook cannot measure, so this hook counts code edits instead. A small edit is at most three edit calls to code files in one user turn, none holding more than 80 lines of text, old and new together. Both numbers are a first guess.
- Check logic:
  1. Ignore a call whose hook input contains `"agent_id"`: it is a subagent's own edit.
  2. Count only code files: a file in a project-os repo that is not on HC-001's exempt list. `hooks/shared/code-path.sh` holds that list and the search for the file's repo, for this hook and HC-001 both. A template placeholder snapshot counts as no repo.
  3. Count the edit calls per session and `prompt_id` (one user turn) in a small state file in `${TMPDIR:-/tmp}`. Unlike HC-013 it counts the calls a Code Mode script makes (`tool_use_id` starting `repl_`), because it counts edits and not requests to the model. Calls that run at the same moment may lose a count.
  4. Warn once per user turn: at the fourth edit call to code files, or at the first one holding more than 80 lines. The warning says how many code edits the turn has made, to hand the rest to a background `implementer` with the task note's path and end the turn, and to carry on only if the change is nearly finished.
  5. `PROJECT_OS_MAIN_EDITS` sets how many edit calls are small, 3 by default. `0` or a value that is not a number turns the whole warning off; a repo sets it in `.claude/settings.json` `env`.
- Implementations: Claude Code `hooks/main-edit-warning.sh`, registered for `PreToolUse` with the matcher `Write|Edit`. It returns `additionalContext` and no `permissionDecision`, so it never refuses an edit and the permission question is unchanged. It uses bash and `jq`, no Python. An edit made through the shell is not seen. Codex has no equivalent: its hook input does not say whether a call came from a subagent.
- On failure: fail open. Unreadable input, a missing tool, a missing shared file or a state file that cannot be written gives exit 0 with no output.
- Test: `bash tools/scripts/test-handover.sh`.

## HC-016: The estimate reminder

- Trigger: a background helper finishes, or the main session sets a task note to `done`.
- Rule: `ESTIMATES.md`, "Rules": the saved time is revised when a task finishes. Reason: the rule alone was not followed. On 2026-12-29 a job of 65 minutes revised its time once, five minutes in, although several tasks and helpers finished after that (project-os-dev TASK-0245). The line above the prompt and the cockpit then show a time nobody has looked at since. It is a contract of its own, not part of HC-013: it has another trigger, and another off switch.
- Check logic:
  1. Ignore a call whose hook input contains `"agent_id"`: it is a sub-agent's own. Only the main session estimates.
  2. A finished helper is a submitted prompt that starts with `<task-notification>` and whose summary begins `Agent "` or `Dynamic workflow "`, whether the helper completed, failed or was killed. A background shell command and a monitor's event send the same tag and are not helpers (HC-006 draws the same line). A prompt of the person's that only quotes the tag is an ordinary prompt.
  3. A task set to `done` is a `Write` or `Edit` of a `TASK-<number>*.md` file whose reported patch adds the line `status: done` and does not also remove it. When no patch is reported, as a call from a Code Mode script may do, an `Edit` counts when its new text holds that line and its old text does not. A new note written as `done` does not count. An edit made through the shell is not seen.
  4. Speak only about an open estimate that was last saved two minutes ago or more, and not within two minutes of the last reminder, so that helpers finishing seconds apart are answered once, also when the answer was "it still holds" and nothing was saved. The last reminder's time is kept in `.project-os/estimates/<session id>.reminded`.
  5. The context says what finished, the saved time and range as local clock times, how long ago it was saved, and to revise it with `estimate.py` or to say that it still holds. When the latest time has passed, it says so and asks for a new one.
  6. `PROJECT_OS_ESTIMATE_REMINDER=0`, or a value that is not a positive number, turns it off; a repo sets it in `.claude/settings.json` `env`.
- Implementations: Claude Code `hooks/estimate-reminder.sh`, registered for `UserPromptSubmit` and for `PostToolUse` with the matcher `Write|Edit`. The script only recognises the two events, in plain bash. `tools/scripts/estimate.py --remind` reads the estimate, so the file has one reader, and Python starts only when one of the events happened in a session that has an estimate file. It returns `additionalContext` only, so it never refuses or delays a call. Codex: none. Codex has no estimate in this version (project-os-dev FEAT-0045), so there is nothing to remind about.
- On failure: fail open. Anything unexpected exits 0 with no output.
- Test: `bash tools/scripts/test-handover.sh`.

## Legacy CHC-* code mapping

Earlier revisions numbered these contracts `CHC-001`..`CHC-006` in a different order. For downstream docs that still cite them: CHC-001 → HC-002, CHC-002 → HC-001, CHC-003 → HC-004, CHC-004 → HC-003, CHC-005 → HC-006, CHC-006 → HC-007. (HC-005 risk-scan had no CHC code.)
