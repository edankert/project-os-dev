---
type: "[[feature]]"
id: FEAT-0041
aliases: ["FEAT-0041"]
title: "A project-os mod draws the project line above the Claude Code prompt, catches files edited from the shell, and names a session running on the wrong model"
status: doing
phase: ""
owner: user:edwin
created: 2026-10-14
updated: 2026-10-21
source: ["project-os-cockpit, 2026-10-08: Edwin asked for a review of Claude Code mods for project-os and the cockpit; the plan, cockpit PHASE-046, recorded two follow-ups for project-os and filed neither", "project-os-dev, 2026-10-14: Edwin asked which parts belong in project-os and which in the cockpit, then: 'yes, file them and update FEAT-0157'", "project-os-cockpit, 2026-10-14, Edwin choosing how to finish PHASE-046: 'Build FEAT-0041 too' (build project-os's mod and its line upstream first, then FEAT-0157, then test); he rejected building only the cockpit parts now, and the cockpit drawing its own temporary line"]
goal: "A Claude Code session in any project-os repo loads a small project-os mod that shows where the project stands on one line above the prompt, notices files changed from the shell, and warns when the session runs on a model other than the pinned one, in every repo and not only in cockpit terminals."
requirements: []
tasks:
  - "[[TASK-0198-Two-Plugins-Share-The-Line-Above-The-Prompt-Checked-Live]]"
  - "[[TASK-0199-The-Mod-Reaches-Every-Repo-Through-The-Template-Sync]]"
  - "[[TASK-0200-A-File-Changed-From-The-Shell-Counts-As-A-Write-At-Close-Out]]"
  - "[[TASK-0201-A-Session-On-The-Wrong-Model-Is-Named-At-Start]]"
  - "[[TASK-0202-The-Project-Line-Above-The-Prompt]]"
  - "[[TASK-0203-The-Mod-Is-Pinned-Tested-In-CI-And-Synced-To-The-Cockpit]]"
  - "[[TASK-0204-The-Committed-State-Check-Copies-The-Repo-Under-Its-Own-Folder-Name]]"
  - "[[TASK-0209-FEAT-0041-Review-Round-1-Fixes]]"
  - "[[TASK-0220-A-Terminal-Can-Turn-Off-The-Project-Line]]"
issues: ["[[ISS-0106-Project-Os-As-A-Plugin]]"]
release: ""
acceptance_exception: ""
acceptance: "[[TST-0047-A-Claude-Session-Shows-The-Project-Line-And-Names-A-Wrong-Model-And-A-Shell-Edit]]"
design: ""
reviewed_by: ["model:claude-opus-5-5 (independent-reviewer, round 1, A)", "model:claude-opus-5-5 (independent-reviewer, round 1, B)", "model:claude-opus-5-5 (independent-reviewer, round 2)"]
review_date: 2026-10-21
review_verdict: changes-requested
review_round: 2
related:
  - "[[ISS-0106-Project-Os-As-A-Plugin]]"
  - "[[REFERENCE-PROJECT-LINE-CONTRACT]]"
  - "[[RISK-0006-The-Project-Os-Mod-Runs-Unsandboxed-In-Every-Session-On-A-New-Interface]]"
  - "[[project-os-cockpit#PHASE-046-A-Claude-Session-Talks-To-The-Cockpit-Through-A-Plugin]]"
  - "[[project-os-cockpit#FEAT-0156-Claude-Sessions-Report-Through-The-Cockpit-Plugin]]"
  - "[[project-os-cockpit#FEAT-0157-The-Project-State-Sits-Above-The-Claude-Prompt]]"
  - "[[project-os-cockpit#REFERENCE-FUNCTION-HOOKS-REVIEW]]"
---

# A project-os mod draws the project line, catches shell edits, and names a wrong model

**Started 2026-10-14.** Edwin chose to finish cockpit PHASE-046 by building this feature first, upstream, then cockpit [[project-os-cockpit#FEAT-0157-The-Project-State-Sits-Above-The-Claude-Prompt|FEAT-0157]], then testing both. The delivery plan is `plan/PLAN.md`; the acceptance check is [[TST-0047-A-Claude-Session-Shows-The-Project-Line-And-Names-A-Wrong-Model-And-A-Shell-Edit|TST-0047]].

## Acceptance Criteria

Written 2026-10-21, after round 1 of the review found the note had none. Each restates a Scope item of the first version.

1. After a template sync, a repo's Claude Code sessions load the project-os plugin from the repo folder, with nothing installed per machine. The registration in `.claude/settings.json` uses a marketplace name unique to the project, and a repo that turned the plugin off stays off.
2. When a main-loop turn that ran a tool leaves any file changed, added, or changed again, tracked or untracked, the HC-006 marker is written before the close-out check runs, as after an Edit-tool write. A turn that ran no tool leaves none.
3. A session whose model does not honour the repo's pin shows a warning row above the prompt, and the model's context carries the same sentence. A family pin (`opus`) is honoured by any model of that family; a session on the pinned model, or in a repo with no pin, shows nothing.
4. One line above the prompt shows the focus item with its status and phase, the validator's error count, the REVIEW-STALE count and the route. Each is read by the repo's own scripts in the background, never while drawing; one that could not be read is left out, never shown as zero. The line follows the notes: a change to `SNAPSHOT.yaml` or `docs/`, during a turn or between turns, shows by the end of the next turn at the latest.
5. Another plugin's `segment:*` nodes are joined to the end of the line, and the line is cut from the right in a narrow terminal.

## Review

**Round 1, 2026-10-21: changes-requested.** Two `independent-reviewer` sessions (A and B) worked from the same packet in clean contexts. Both are the same model as the author (`claude-opus-5-5`); independence here is the clean context (ADR-0013). The packet was made with `--range 30e2486..d813929` in the template, because the template's commit subjects name the task as "project-os-dev TASK-0199" and the script did not find them.

| # | Claim | Combined verdict | Evidence |
|---|---|---|---|
| 0 | The feature's acceptance criteria | refuted: none existed | Both. Written above, 2026-10-21. |
| S1 | The sync places the plugin and registers it | holds | Both: the manifest makes `tools/adapters/` template-owned and `register_plugin` writes the registration. B: three mutations of the generator failed 2, 7 and 4 tests. B saw the plugin load in a live `claude -p` in project-os-cockpit. A: `setdefault` → assignment failed 2 tests. |
| S1b | It reaches every repo | not checked | Both: 4 of 13 repos carry it today. The rest get it at their next template sync. |
| S2 | A file changed from the shell counts as a write | refuted in part | Both: a second change to a file that was already untracked is missed (`git status` still shows `?? path`, and `git diff HEAD` leaves untracked files out). B showed it with a new file in an untracked folder: `before=3785544511 17 after=3785544511 17`. A: removing both `git diff` clauses left all 16 tests passing, because the tests fake git's output. |
| S3 | A wrong model is named, on the line and in context | holds | B, live: `claude -p --model haiku` in the cockpit quoted "This session runs claude-haiku-5-5; this repo pins opus …". |
| S4 | The line's facts, read in the background | holds; refuted for "stays current" | Both: the parsers match the scripts' output. B: replacing `if (after.docs !== before.docs) refresh($)` with nothing left 16 of 16 passing, and a change made between turns is never picked up. |
| S5 | Another plugin's segment is joined | holds (tests) | Both. |
| T | TST-0047 guards the behaviour | not checked: never walked | Both. Its step 4 edits a tracked file, so it would not catch the untracked gap. |

**Round 2, 2026-10-21: changes-requested, for the walk alone.** One `independent-reviewer` session checked project-os ca2a22d and 195f398 from a round-2 packet. **Fixed:** the criteria (0); the untracked-file gap (S2), shown by deleting the `git hash-object` line, which fails exactly the three untracked cases in `test-plugin-fingerprint.sh`, a test CI runs; and the line staying current (S4), where each of the two re-reads, removed, now fails a test. **Not fixed: T**, because TST-0047 has not been walked. S1b (every repo) stays unchecked until the fleet syncs.

**Other observations, and what was done:**

- The marker counts changes another session or the person made during the turn, so a turn that only answered a question can be blocked (A): **narrowed**, the marker is written only when the turn ran a tool. A turn that ran a tool while someone else edited still counts; that is recorded in the criterion's wording above.
- `modelKey` keeps a parenthesised suffix such as "(1M context)" (A): **fixed**.
- A pin of `default` or `opusplan` would warn on every session (A): **fixed**, `default` is honoured by any model and `opusplan` by Opus or Sonnet.
- From 2026-11-18 a REVIEW-STALE line is an `ERROR` and would count twice (A): **fixed**, the error count leaves REVIEW-STALE lines out.
- The header said nothing here "ever blocks or slows a turn", but the Stop hook waits for one fingerprint (B): **reworded** to say so.
- ADAPTER.md says Claude Code writes `plugin/.claude-plugin/types/` each time it loads the plugin, and none was found after a load (B); `claude plugin list` does not show the plugin (B): **ADAPTER.md corrected** to say when the folder appears and how to see that the plugin loaded.

The fixes are [[TASK-0209-FEAT-0041-Review-Round-1-Fixes|TASK-0209]]; the packet script's gap is [[TASK-0210-The-Review-Packet-Reads-A-Block-List-Of-Tasks|TASK-0210]].

## Goal

A Claude Code session in any project-os repo loads a small mod that project-os ships. A mod is TypeScript inside a Claude Code plugin, which Claude Code runs in its own process. The first version does three things the shell hooks cannot. It shows where the project stands on one line above the prompt. It notices files that were changed from the shell. It warns when the session runs on a model other than the pinned one. All three work in every repo, whether or not the session runs in a cockpit terminal.

## Scope

**The first version:**

1. **The mod reaches every repo.** The template sync places the plugin in each repo and registers it in `.claude/settings.json`, the way it already generates `.claude/agents/` and `.claude/skills/`. This is [[ISS-0106-Project-Os-As-A-Plugin]]'s option (a). Without it the mod would load only where something sets `CLAUDE_CODE_PLUGIN_DIRS`, which today is only a cockpit terminal.
2. **Files changed from the shell count as writes.** Before the close-out check runs at the end of a turn, the mod compares `git status --porcelain` with the start of the turn. A file edited with `sed -i` or by a script run through Bash then counts as a write, so the HC-006 close-out check applies to it as it does to an Edit-tool write. HC-001, the document-first gate, still cannot stop such an edit before it happens. The mod can only name it afterwards.
3. **A session on the wrong model is named at start.** At `session.start`, the mod compares the session's model with `model` in `.claude/settings.json`. When they differ it draws a warning row above the prompt and tells the model too. A resumed session keeps the model its transcript was saved with, whatever the pin says.
4. **The project line.** One line above the prompt shows the focus item with its status and phase, the validator's error count, the REVIEW-STALE count, and the routing hint (HC-008). Every fact is computed in the background by the repo's own scripts, never while drawing.
5. **Room for the cockpit's facts on the same line.** The line is drawn so that another plugin can add a segment to its end through Claude Code's drawing chain. The cockpit plugin uses this to add what needs the person and an "Open in cockpit" button. project-os never names the cockpit. The rules are [[REFERENCE-PROJECT-LINE-CONTRACT]].

**Later, once the first version has shown the interface can be pinned:**

- HC-006's session marker held in the mod's memory, not in a marker file.
- HC-010's review budget counted from `agent.spawn` and `tool.call` events, replacing `review-budget.sh` and `review-budget.py` for Claude Code.
- Taking the routing hint out of the model's context. The first version shows it to the person on the line and leaves the UserPromptSubmit hook alone, because the model reads the hint to decide when to delegate.
- Commands that answer at once without starting an AI turn, prefixed so they do not clash with Claude Code's own (`/pos-q <ID>` runs `snapshot-query.py`, `/pos-validate` runs the validator, `/pos-where` shows where the focus phase stands).
- The same shell-edit check for Codex, for example `dispatch.py` running `git status` at Stop.

**Out of scope:**

- HC-001 and HC-003 stay shell scripts. They work, they are tested, and Codex uses the same contracts.
- Everything that needs the cockpit's background service: telemetry, dispatch, answering permission prompts, and the cockpit's facts on the line. Those are cockpit PHASE-046.
- A plugin marketplace (ISS-0106 options (b) and (c)).

## Findings

- Mods shipped in Claude Code v2.1.287. The installed version on 2026-10-14 is 2.1.300. The interface is weeks old, so the mod declares the version it was tested on, and CI runs `claude plugin validate` and `claude plugin test` ([[RISK-0006-The-Project-Os-Mod-Runs-Unsandboxed-In-Every-Session-On-A-New-Interface|RISK-0006]]).
- `tools/instructions/HOOKS.md` stays the source of each contract. The mod is the Claude Code way of meeting it, beside the shell hooks and Codex's `dispatch.py`. HC-006 gains the mod under "Implementations"; the wrong-model warning and the project line become two new contracts, because no existing one describes them.
- A mod runs with the user's permissions and no sandbox. This mod never answers a permission check. It reads events, runs `git status` and the repo's own scripts, writes the HC-006 session marker, and draws.
- `claude plugin marketplace add` takes `--scope project`, which declares a marketplace in the repo's own `.claude/settings.json`. A folder inside the repo can therefore be offered to every session there. Whether a person must still confirm the install once per machine is not yet tried; TASK-0198 checks it.
- Drawing appears only in the terminal and the Desktop app. Hooks also run in VS Code, `claude -p` and cloud sessions, where nothing drawn is seen. So the wrong-model warning is also added to the model's context (`prompt.context`), where the transcript keeps it.
- **No phase.** This repo's phase rule (phase-planning, "When a phase is too small") says one feature and one issue do not make a phase, and no standing phase covers the Claude Code adapter. [[PHASE-0006-Codex-Native-Adapter]] is about Codex.

## Decisions

- **Loading is ISS-0106 option (a)**, decided at start as that issue asked. The sync generates the plugin; nothing is renamed; no marketplace is published. ISS-0106 said an ADR is needed only for (b) or (c), so none is written. Recorded by the planning session on 2026-10-14; Edwin may overturn it.
- **Open question 2 (a shell edit with no focus item: warn or block?)** is answered by scope item 2. A shell edit writes the same session marker an Edit-tool write does, so HC-006 treats it exactly the same way. The mod adds no rule of its own.
- **Open question 3 (Codex parity)** is deferred to "Later". The first version is Claude Code only, like HC-010's budget.
- **Open question 4 (do the line and the commands stay here?)** The line is in the first version, because cockpit FEAT-0157 needs it. The `/pos-*` commands stay under "Later".
- **The cockpit's facts arrive through the drawing, not through a call from the mod** ([[REFERENCE-PROJECT-LINE-CONTRACT]]). The cockpit coordinator asked for this on 2026-10-14 so project-os stays free of cockpit knowledge.

## Verification

Full run on 2026-10-21, project-os template 8bac993, where the code lives:

- Every `tools/scripts/test-*.sh`: 34 of 34 pass, `test-plugin-registration.sh` (10 cases) among them.
- `claude plugin validate` and `claude plugin test tools/adapters/claude-code/plugin` (Claude Code 2.1.303): validation passed with warnings; 16 pass, 0 fail.
- Template CI on 8bac993 green, including the step that validates and tests the plugin on Claude Code 2.1.300. It is the first run to reach that step: ISS-0107 had stopped every earlier one before it.
- project-os-dev CI on 158d697 green (44 test commands).

## Links

- Plan: `plan/PLAN.md`
- Cockpit plan: [[project-os-cockpit#PHASE-046-A-Claude-Session-Talks-To-The-Cockpit-Through-A-Plugin]].
- Hook contracts: `tools/instructions/HOOKS.md` (HC-002, HC-006, HC-008, HC-010).
