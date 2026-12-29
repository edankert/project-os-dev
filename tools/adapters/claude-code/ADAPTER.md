---
type: adapter
tool: claude-code
status: active
owner: group:maintainers
created: 2026-03-08
updated: 2026-11-20
---

# Claude Code Adapter

## Overview

Claude Code reads project instructions from `CLAUDE.md` in the repo root. It supports `@file` imports to include content from other files, making it well-suited for the project-os instruction model.

## Native instruction format

- **File**: `CLAUDE.md` (repo root)
- **Syntax**: Markdown with `@path/to/file.md` import directives
- **Overflow**: Additional rules in `.claude/rules/*.md` (auto-loaded, no import needed)
- **Limit**: Keep `CLAUDE.md` concise; Claude Code reads it at every session start

## Native skills, subagent, and one-step install (generated)

`python3 tools/scripts/generate-adapters.py --install-hooks` derives the full native adapter surface from the canonical playbooks in one idempotent step:

- `.claude/skills/<name>/SKILL.md` — one native skill per `tools/skills/*/SKILL.md` playbook, auto-discovered by Claude Code and invocable as `/<name>` (e.g. `/close-out`, `/issue-intake`). Each generated skill's `description` carries the playbook's "When to use" triggers so Claude invokes it unprompted; its body directs execution back to the canonical playbook, which stays the single source of truth.
- `.claude/agents/planner.md` — subagent implementing the LIFECYCLE.md preflight pass (classify, allocate IDs, update the snapshot, create notes), pinned to a fixed Claude model. See "Delegation and model pins" below.
- `.claude/agents/independent-reviewer.md` — subagent implementing the QUALITY.md independent-review pass, pinned to a fixed Claude model so `reviewed_by` is deterministic. What makes the review independent is a clean context, not a different vendor (`QUALITY.md`, "Independent review (clean-context)"); an external tool or a human may still review, with the frontmatter recorded by hand.
- `.claude/agents/implementer.md` — subagent that implements one task from its note: the code, its tests and a test run. It sets no status and does not commit.
- `.claude/agents/closer.md` — subagent for LIFECYCLE.md close-out of finished, tested work: statuses, the change note, the validator and the commit.
- `.claude/agents/scout.md` — read-only subagent for a question that means opening many notes or files.
- `.claude/settings.json` hooks — installed by `--install-hooks`. It copies `hooks.json` when the file is absent, and adds the `hooks` key when other settings exist. When a `hooks` key is already there, it adds each template hook command the key lacks under its event, into the entry with the same matcher or a new one, and removes or reorders nothing; a repo's own hooks and matchers stay. `--force-hooks` replaces the key with the template's.
- `.cursor/rules/*.mdc` — the Cursor adapter's rule files, generated from the same sources (see `../cursor/ADAPTER.md`).
- `.claude-plugin/marketplace.json` and two keys in `.claude/settings.json` — the repo's own marketplace for the project-os plugin, and its registration. See "The project-os plugin" below.

Generated files are marked with a do-not-edit header. `--check` verifies they are current without writing (usable at pre-commit/CI). Re-run the generator after any change to `tools/skills/` or `tools/instructions/` (`tools/skills/adapter-sync/SKILL.md` step 1).

## Import strategy

The `CLAUDE.md` file should import project-os instruction files using `@` imports. This keeps rules maintained in one place (`tools/instructions/`) while delivered natively to Claude Code.

### Reference CLAUDE.md

```markdown
# Project: <project-name>

The session-start hook prints the current focus and in-flight work from SNAPSHOT.yaml.
Read CONTEXT.md for the full project-os contract, edit policy, and invariants.

## project-os documentation system (core rules -- always active)

@tools/instructions/LIFECYCLE.md
@tools/instructions/STATUSES.md
@tools/instructions/QUALITY.md

## Reference instructions (read when relevant)

These files contain detailed rules. Read them when performing the related operation:
- Snapshot structure and update rules: tools/instructions/SNAPSHOT.md
- Allowed taxonomy values: tools/instructions/TAXONOMY.md
- Required link graphs: tools/instructions/TRACEABILITY.md
- ADR conventions: tools/instructions/DECISIONS.md
- Ownership rules: tools/instructions/OWNERSHIP.md
- Obsidian conventions: tools/instructions/OBSIDIAN.md
- Handoff/recovery: tools/instructions/HANDOFF.md
- Importing from existing projects: tools/instructions/IMPORTING.md
- Syncing template updates: tools/instructions/SYNCING.md
- Hook contracts: tools/instructions/HOOKS.md
- Markdown formatting: tools/instructions/MARKDOWN.md
- Writing clearly (prose, commit messages, replies): tools/instructions/WRITING.md
- Acceptance tests and the release test: tools/instructions/TESTING.md
- Test runs and CI results you can watch: tools/instructions/TEST-RUNS.md
- When the person is needed again (estimates): tools/instructions/ESTIMATES.md

## Skill playbooks (read before performing these operations)

- Issue intake: tools/skills/issue-intake/SKILL.md
- Phase planning: tools/skills/phase-planning/SKILL.md
- Feature scaffold: tools/skills/feature-scaffold/SKILL.md
- Task breakdown: tools/skills/task-breakdown/SKILL.md
- Close-out: tools/skills/close-out/SKILL.md
- Change note: tools/skills/change-note/SKILL.md
- Status transition: tools/skills/status-transition/SKILL.md
- Snapshot sync: tools/skills/snapshot-sync/SKILL.md
- Test authoring: tools/skills/test-authoring/SKILL.md
- ADR authoring: tools/skills/adr-authoring/SKILL.md
- Risk scan: tools/skills/risk-scan/SKILL.md
- Independent review: tools/skills/independent-review/SKILL.md
- Docs audit: tools/skills/docs-audit/SKILL.md
- Ad-hoc intake: tools/skills/ad-hoc-intake/SKILL.md
- Inbox triage: tools/skills/inbox-triage/SKILL.md
- Workflow authoring: tools/skills/workflow-authoring/SKILL.md
- Backlog grooming: tools/skills/backlog-grooming/SKILL.md
- Risk mitigation: tools/skills/risk-mitigation-planning/SKILL.md
- Impact analysis: tools/skills/impact-analysis/SKILL.md
- Release preparation: tools/skills/release-prep/SKILL.md
- Release verification: tools/skills/release-verification/SKILL.md
- Adapter sync: tools/skills/adapter-sync/SKILL.md
- Project init: tools/skills/project-init/SKILL.md
- Project derive: tools/skills/project-derive/SKILL.md
- Design authoring: tools/skills/design-authoring/SKILL.md
- Release test procedure: tools/skills/release-test-procedure/SKILL.md
- Release test preparation: tools/skills/release-test-prep/SKILL.md
```

### Notes

- The `@` imports inline the content of each file into Claude Code's context when the CLAUDE.md is loaded
- Core rules (LIFECYCLE) are always imported because it governs every interaction
- STATUSES and QUALITY are imported too in the reference CLAUDE.md above; the other instruction files are listed as references and read on demand
- Reference instructions are listed as paths (not imported) to keep context window lean
- Skill playbooks are listed as paths for the same reason

## Hook support

Claude Code supports shell hooks via project-level settings files. project-os hooks should be installed in the **project repo** (not `~/.claude/`) because they reference project-specific files (SNAPSHOT.yaml, note frontmatter).

### Where to install

| File | Committed | Scope | Use when |
|---|---|---|---|
| `.claude/settings.json` | Yes (shared) | Everyone who clones | **Default** — hooks enforce shared project rules |
| `.claude/settings.local.json` | No (gitignored) | Just you | Personal testing before committing |

**Use `.claude/settings.json`** (committed) as the default. project-os hooks enforce project rules (document-first, verification gating), so all team members should get them automatically.

### Installation

Preferred (installs hooks and regenerates the native skills/subagent/Cursor rules in one idempotent step):

```bash
python3 tools/scripts/generate-adapters.py --install-hooks
```

`--install-hooks` also sets the executable bit on every file in `hooks/`, and it does that even when an existing `hooks` key needs nothing added. Settings register each hook by bare path with no interpreter in front, so a hook without the bit fails with `Permission denied` on every event; re-run the command after any sync that brings in a new hook. If `git config core.fileMode` is `false` in your repo, git ignores the bit you just set, and a fresh clone gets an unexecutable hook again — record it once with `git update-index --chmod=+x tools/adapters/claude-code/hooks/*` and commit.

Manual fallback: copy `hooks.json` from this adapter directory into `.claude/settings.json` (merge the `hooks` key if the file already has other settings), then `chmod +x tools/adapters/claude-code/hooks/*`.

> **Note:** Hook commands use `$CLAUDE_PROJECT_DIR` for reliable path resolution. Claude Code does not guarantee hooks run from the project root, so relative paths are unreliable.

### Hook events and types

| Event | Hooks | Type | Purpose |
|---|---|---|---|
| `PreToolUse` | HC-001 Document-First | `command` | Reads SNAPSHOT.yaml, blocks code edits without focus |
| `PreToolUse` | HC-015 Main-session Edit Warning | `command` | Advisory, never refuses: once per user turn, at the main session's 4th edit call to code files or its first holding more than 80 lines, says to hand the rest to a background `implementer`. A sub-agent's edit is silent. `PROJECT_OS_MAIN_EDITS` sets the number of small edit calls (default 3); `0` turns it off |
| `PreToolUse` | HC-003 Verification Gate | `command` | **Blocking**: denies a transition to a terminal status while linked TST-* notes are not `passing` (the statuses are listed once in HOOKS.md HC-003) (recorded `verification_waiver` escapes; no linked test → `ask`) |
| `PostToolUse` | HC-004 Phase Alignment | `command` | Detects status→doing, reminds about phase check |
| `PostToolUse` | HC-005 Risk Scan Trigger | `command` | Detects package/env/CI file changes |
| `PostToolUse` | HC-006 Session Touch | `command` | Records that the session wrote a file, so the Stop hook can tell a turn that did work from one that did not |
| `Stop` | HC-006 Close-out Check + HC-007 Docs Validation | `command` | Runs `tools/scripts/validate-docs.sh` and blocks stop on violations every time; checks focus is cleared, and forces close-out if not — but only on a stop that follows a write. While a helper (a sub-agent or a workflow) is still running it does none of this and lets the stop through |
| `SessionStart` | HC-002 Startup orientation | `command` | Prints focus, counts and in-flight items from `tools/scripts/snapshot-slice.py`; the old reminder only when that fails |
| `UserPromptSubmit` | HC-008 Delegation Hint | `command` | Advisory: states the focus item, its status and its phase, and who writes the note for new work; names the planner only for a multi-item scaffold or an ambiguous ask, the reviewer only in review states, and the `implementer`, `closer` and `scout` in the execution state |
| `PostToolUse` | HC-013 Hand-over Reminder | `command` | Advisory: at the main session's 15th tool call in a turn, and every 30 after it, reminds the model to hand implementation, close-out or bulk reading to a subagent, and names `estimate.py` when the session has no open estimate. Plain bash, no Python |
| `UserPromptSubmit` and `PostToolUse` (`Write\|Edit`) | HC-016 Estimate Reminder | `command` | Advisory: when a background helper finishes, or the main session sets a task note to `done`, asks to revise the open estimate. `PROJECT_OS_ESTIMATE_REMINDER=0` turns it off. The rule is in `HOOKS.md`, HC-016 |
| `PreToolUse` (`Agent\|Task`) | HC-014 Agent Model Pin | `command` | **Blocking**: gives a hand-over that passes no `model` the model the routing table names for the main session's model, and denies one whose `model` differs from the model that applies (the table's, else the pin in `.claude/agents/<type>.md`) |

**All hooks are `command` type** (fast shell scripts, no API calls). This avoids LLM cost/latency and 529 overload errors. Stop hooks use `{decision: "block", reason: "..."}` to force continuation. All scripts use `$CLAUDE_PROJECT_DIR` for path resolution. HC-003 and HC-007 need `python3` on PATH (stdlib only); they fail open with a note if it is missing, so a broken runtime never bricks edits — but treat that note as a setup error.

Session hooks are the innermost of the three enforcement layers `tools/instructions/QUALITY.md` "Documentation Fidelity" names; `bash tools/scripts/install-git-hooks.sh` installs the pre-commit one.

See `tools/instructions/HOOKS.md` for the full hook contract specifications and `hooks/` in this directory for the implementations.

## Delegation and model pins (lifecycle phase → agent)

Claude Code has no built-in "model A for planning, model B for execution" split for project-os phases; the only native combo alias is `opusplan` (Opus in plan mode → Sonnet for execution), and it governs the main loop only. project-os routes by lifecycle phase through the five generated subagents instead, since a subagent's `model` frontmatter is the one place a model can be pinned declaratively — and it takes precedence over the session model, so the pins hold whatever the session runs.

| Lifecycle phase | Runs in | Model |
|---|---|---|
| Preflight / planning (LIFECYCLE preflight) | the main loop for a single issue or task; the `planner` subagent for a multi-item scaffold or an ambiguous ask | pinned — `PLANNER_MODEL` in `tools/scripts/generate-adapters.py` |
| Implementation of a task that has a note | `implementer` subagent | pinned — `IMPLEMENTER_MODEL` in the same file |
| Small changes | the main loop | the session model (`model` in `.claude/settings.json`, or `/model`) |
| Close-out (LIFECYCLE close-out) | `closer` subagent | pinned — `CLOSER_MODEL` in the same file |
| Bulk reading (many notes or files) | `scout` subagent | pinned — `SCOUT_MODEL` in the same file |
| Independent review (LIFECYCLE close-out, QUALITY gate) | `independent-reviewer` subagent | pinned — `REVIEWER_MODEL` in the same file |

**Who does the work.** The session's model talks to the user, scopes the work, writes or checks the note, and judges the result. When work goes to a background helper is stated once, in `../../instructions/LIFECYCLE.md`, "Execution". The helpers are `implementer` for a task that has a note, `closer` for close-out and `scout` for reading many notes or files. Pass each the note's path and one sentence on what the result enables. Before you report, read the diff and the test output: a sub-agent's report is a claim. Reason: a sub-agent runs on a cheaper model where the tool can pin one, and its tool output stays out of the session's context.

Edwin chose the set-up above on 2026-11-20 from a benchmark in project-os-cockpit (`docs/reference/model-routing-benchmark-2026-11-20.md`). A capable session model handing runs to subagents cost 1.34 times as much as Opus alone. The capable model doing everything itself cost 2.19 times as much. Each set-up ran once, so a difference under about 30% is not a finding. The hand-over pays most when the session model costs more than the subagent's. A `model` passed on an `Agent` call would override an agent file's pin, so HC-014 denies a call that passes a model other than the one that applies. HC-013 reminds the session to hand over when a turn runs long; `PROJECT_OS_HANDOVER_AFTER=0` in a repo's `.claude/settings.json` `env` switches that reminder off. HC-015 warns the main session when its own code edits stop being small; `PROJECT_OS_MAIN_EDITS` in the same place sets how many edit calls count as small (3 by default), and `0` switches the warning off.

The pins are a choice revisited at each model release, not a standing claim about the strongest model available. As of 2026-12-22 both are `claude-opus-5-6` at `effort: medium`, on Edwin's instruction (project-os-dev TASK-0238). From 2026-09-24 they were `claude-opus-5-5` (project-os-dev TASK-0156; before that `claude-opus-5`, ISS-0057 and ISS-0058): the Opus 5.5 prompting guide reports that at `medium` it matches or beats Opus 5 at `high` with fewer tokens. Opus 5 was first chosen because it lists at half of Fable 5.1 per token, ADR-0013 makes the reviewer's model a preference rather than a gate, and nothing about the planner is a gate at all. Which model is cheaper *per task* is unmeasured — fewer tokens at a higher price can win — so treat the pins as a current choice, not a finding. Planning and adversarial review reward capability; the model guides also say review quality holds at lower effort, so the reviewer does not need the highest effort the harness allows. Measure on your own work before raising it.

**What makes the review independent is stated once, in `QUALITY.md` "Independent review (clean-context)"** (ADR-0013), and a subagent provides it by construction. The pinned model being the same as the authoring model is expected and is not a defect; what must never happen is the authoring session reviewing its own work. `reviewed_by` records the model as provenance, not as a compliance token.

`HC-008` (`hooks/model-routing-hint.sh`) injects a per-prompt line stating the focus item, its status and its phase, and who writes the note for new work; it recommends the planner only for a multi-item scaffold or an ambiguous ask and the reviewer only in review states. In the execution state it names the `implementer`, `closer` and `scout`, and says to run them in the background and end the turn. A hook cannot change the session model, so the hint is advisory and the pins do the routing. The script keeps its filename so existing `.claude/settings.json` files keep resolving.

Two Claude Code behaviours to know when relying on this. A **resumed** session keeps the model its transcript was saved with, regardless of the `model` key in `.claude/settings.json`; check `/model` if it matters, or start a fresh session. And the agent-file watcher only covers directories that **existed at session start**: creating `.claude/agents/` for the first time needs a new session before the subagents resolve. Edits to an agent file were expected to hot-reload, but on 2026-09-24 two reviewers launched after `planner.md` and `independent-reviewer.md` were regenerated both ran the old definition, body and model pin (project-os-dev TASK-0156). After retargeting the pins, start a new session before relying on them.

**The routing table: the subagents' models follow the main session's model.** With Opus as the main session, the `implementer` runs on Sonnet 5.6; with Fable, or with a main model the hook cannot learn, every subagent runs on its file's pin as above. Edwin chose this on 2026-11-21 from project-os-cockpit's measurement of an Opus main session (`docs/reference/model-routing-opus-in-front-2026-11-21.md`, FEAT-0187). The generator holds the table as `ROUTING` beside the pins and writes it to `.claude/project-os-routing.json`, which `--check` covers like every other generated file:

| Subagent | Main session on Fable (the files' pins) | Main session on Opus |
|---|---|---|
| `implementer` | `claude-opus-5-6` | `claude-sonnet-5-6` |
| `closer` | `claude-sonnet-5-6` | `claude-sonnet-5-6` |
| `scout` | `claude-sonnet-5-6` | `claude-sonnet-5-6` |
| `planner` | `claude-opus-5-6` | `claude-opus-5-6` |
| `independent-reviewer` | `claude-opus-5-6` | `claude-opus-5-6` |

A main model of any other family, such as Sonnet or Haiku, has no row and changes nothing. The pin hook (HC-014) does the routing, because an agent file can hold only one model. It learns the main session's model from the end of the transcript, else from `ANTHROPIC_MODEL`, else from the `model` setting, and rewrites a hand-over that passes no `model` to the table's model. The rewrite passes the family name (`sonnet`), because the Agent tool's `model` takes only a family; Claude Code picks the version, which is Sonnet 5.5 as of 2.1.330. HOOKS.md, HC-014, states the order of sources and what happens when one cannot be read. The record the hook reads in the transcript is not a documented format, so a Claude Code release can change it; the other sources then still apply. The agent files and their descriptions are the same in both rows: an agent's description does not name its model.

To retarget the pins, edit `PLANNER_MODEL`, `REVIEWER_MODEL`, `IMPLEMENTER_MODEL`, `CLOSER_MODEL` or `SCOUT_MODEL` and re-run the generator. To change the Opus row, edit `ROUTING` in the same file (`OPUS_MAIN_IMPLEMENTER_MODEL` holds its one different cell). Downstream repos inherit both the hook and the pins through the template sync plus a generator run (`tools/skills/adapter-sync/SKILL.md`).

## The project-os plugin

Every Claude Code session in a project-os repo loads a small plugin that project-os ships, in `tools/adapters/claude-code/plugin/` (project-os-dev FEAT-0041). A plugin is the only way Claude Code lets code draw above the prompt or read the session's model, and it runs inside Claude Code's own process rather than as a script per event. The shell hooks above stay: they also serve Codex, and they work today.

**How a repo loads it.** The template sync copies the plugin folder, and `generate-adapters.py --install-hooks` (which the sync runs) registers it. Registering takes two files:

- `.claude-plugin/marketplace.json` at the repo root, generated, lists the plugin folder by a path inside the repo. It names a marketplace of the repo's own: `project-os-<project>`, from `project.name` in `SNAPSHOT.yaml` (the folder name when that is the template's placeholder).
- `.claude/settings.json` gets two keys, merged with whatever else is there: `extraKnownMarketplaces` declares that marketplace with `{ "source": "directory", "path": "./" }`, and `enabledPlugins` turns on `project-os@project-os-<project>`.

Claude Code runs the plugin from the repo's folder; it makes no copy. A sync that changes the plugin therefore changes what runs from the next session on, with no version bump and no install. `generate-adapters.py --check` reports a stale `marketplace.json` and a missing registration.

**Why the name differs in every repo.** Claude Code records each marketplace once per machine (`~/.claude/plugins/known_marketplaces.json`), by name, with the absolute path of the repo that registered it. Two repos sharing a name ran each other's copy of the plugin (TASK-0198, Claude Code 2.1.300). If a project is renamed, the generator replaces the old registration with the new name. Claude Code may still hold the old name for that folder; `claude plugin marketplace remove project-os-<old name>` clears it.

**What a person sees the first time.** Nothing to install. On the first session in a repo, Claude Code registers the marketplace in the background and the plugin loads in that same session. Claude Code asks its usual question about trusting a new folder, and nothing else.

**Turning it off in one repo.** Set `"project-os@project-os-<project>": false` under `enabledPlugins`: in `.claude/settings.local.json` for yourself only, or in `.claude/settings.json` for everyone. The generator never turns it back on.

**What Claude Code writes beside it.** Claude Code can write its type declarations into `plugin/.claude-plugin/types/`, with a `.gitignore` of their own. It did so in the template on 2026-10-14, during an interactive session that loaded the plugin through `CLAUDE_CODE_PLUGIN_DIRS`. A load from the repo's registration, a `claude -p` session, `claude plugin validate` and `claude plugin test` did not write it (checked 2026-10-21, Claude Code 2.1.303), so most repos have no such folder. The sync neither copies nor deletes it (`tools/sync/MANIFEST.yaml`, `excludes:`). The plugin's `tsconfig.json` extends the one there, so an editor can check `register.ts` only where the folder exists; the tests run without it.

**Seeing that it loaded.** `claude plugin list` does not show it, because nothing is installed. Start a session with `claude --debug`; the newest file in `~/.claude/debug/` then has the line `hooks module project-os@project-os-<project> loaded`.

**Inside a cockpit terminal** the cockpit's own plugin loads as well, through `CLAUDE_CODE_PLUGIN_DIRS`. The two share the line above the prompt without either naming the other; the contract is in project-os-dev REFERENCE-PROJECT-LINE-CONTRACT.

### What the plugin does

- **A file changed from the shell counts as a write at close-out** (HC-006). The plugin fingerprints the working tree with `hooks/shared/fingerprint.sh` when a main-loop turn starts and when it stops. When the two differ and the turn ran a tool, it leaves the marker `hooks/session-touch.sh` leaves, at the path `hooks/shared/session-marker.sh` gives. The fingerprint covers tracked changes and untracked files' contents; `tools/scripts/test-plugin-fingerprint.sh` runs it on a real repository. A turn that ran no tool leaves no marker, because a change during it was made by someone else. A turn that ran a tool while another session changed the tree still counts; the fingerprint cannot tell whose change it was.
- **A session on the wrong model is named** (HC-011): a warning row above the project line, and the same sentence in the model's context. A session that runs the model `ANTHROPIC_MODEL` chose for its terminal is not warned about.
- **The project line above the prompt** (HC-012): for example `FEAT-0157 doing · PHASE-046 · 2 validator errors · 61 review-stale · route: hand over long runs`. The review-stale number counts the validator's `REVIEW-STALE` errors, and they are left out of the validator errors. A `REVIEW-STALE` warning, which is how a finding the repo already had prints outside the release check, is not counted. It is read at session start, when a turn changes `SNAPSHOT.yaml` or `docs/`, and when a turn starts after they changed in between.
- **When the person is needed again** (project-os-dev FEAT-0045): the line starts with what `tools/scripts/estimate.py --segment` prints, for example `back ~14:40`, `any moment, by 15:10` or `12 min over, was 14:40`, and shows nothing when it prints nothing. When the main session's turn ends, the plugin runs `estimate.py --finish`, after the other Stop hooks, unless a background task is still running or one of those hooks kept the turn going; the estimate then stays open. A turn stopped with Esc sends no Stop, so the plugin finishes its estimate when the turn completes as aborted, and marks it stopped. It also times the main turn's waits for the person (`session.state`) and writes them for the estimate's history. Each call has a ten-second limit and fails quietly. The format and the rules are in `tools/instructions/ESTIMATES.md`.
- **The tests and CI segment at the end of that line** (project-os-dev FEAT-0042): for example `tests 44/139 ✗1 ⏱2 ▶ TST-0270 8m` while a test run is in progress, and `CI ✗ android-tests 8bf1562` while the latest CI run of a workflow on the branch is red. It comes from `tools/scripts/test-status.py --segment`, read with the rest of the line. While a tool call runs, as `git push` does while the pre-push hook runs the tests, or while a run is shown as running, it is re-read every three seconds. Between turns the plugin also runs `tools/scripts/ci-status.py --max-age 300` in the background, so the segment knows CI's state without the drawing touching the network.
- **A terminal can turn the line off** (project-os-dev TASK-0220). With `PROJECT_OS_NO_LINE` set to any non-empty value in the session's environment, the plugin draws no line. It is for a terminal that already shows the same facts some other way, such as one started by a program that draws them beside the terminal. The wrong-model warning is still drawn and still added to the model's context, the close-out marker is still left, the estimate is still finished and its waits still timed, and `ci-status.py --max-age 300` still runs between turns. The routing hint, the segment script, `estimate.py --segment` and the validator are not run for the line, because nothing would show them. An empty value leaves the line on.

Its tests run with `claude plugin test tools/adapters/claude-code/plugin`. Use the binary itself: a shell alias that puts an option before `plugin` makes the command refuse to run.

### Moving the tested version

`plugin.json`'s description names the Claude Code version the plugin was tested on, and the template's CI (`.github/workflows/validate-docs.yml`) installs exactly that version to run `claude plugin validate` and `claude plugin test`. To move to a newer release: install it, run both commands and a live session, then change the version in both places in one commit. The interface is early access and may change between releases, so the pin moves on purpose, never by itself.

### A copy of a repo in a second folder

A clone or worktree of a repo carries the same marketplace name. Claude Code keeps one registration per name per machine, so a session started in the second folder re-points it there, and the next session in the first folder points it back. Each session still loads a plugin, but possibly the other folder's copy until that happens. This matters only when the two copies' plugins differ. `claude plugin marketplace list` shows which folder a name points at.

### The project line

There is one line above the Claude Code prompt, and the project-os plugin draws it. Another plugin may add its own facts to the end of the same line. The two never call each other. Since Claude Code 2.1.330 each plugin draws its own row of the band, and the project-os plugin moves the other plugin's facts from that row onto its line (project-os-cockpit TASK-0838). The cockpit's plugin was the first to add facts this way. The rules were first checked live in Claude Code 2.1.300 (project-os-dev TASK-0198), and rules 4, 6, 7 and 10 were changed for 2.1.330 and checked in a live terminal on 2026-11-21. The history of how they were chosen is project-os-dev REFERENCE-PROJECT-LINE-CONTRACT.

1. **The project-os plugin draws its line as one Box keyed `project-os:line`**, laid out as a row. Its first child is a Text holding the project facts, with `wrap: "truncate-end"`, so a narrow terminal cuts the line from the right.
2. **Another plugin's facts are a Box keyed `segment:<plugin>`**, for example `segment:cockpit`, laid out as a row, at most one row high. Its first child starts with the separator ` · `. Keys of Buttons inside it start with the plugin's name.
3. **Every hook on the band calls `next(e)` first.** If `e.props.hasSurvey` is true, it returns what `next(e)` gave, unchanged.
4. **The project-os plugin moves the segment; the other plugin only draws it.** Claude Code 2.1.330 asks each plugin for a row of its own. What a plugin's `next(e)` returns there is one `{ "type": "engine" }` node, never another plugin's drawing.
   - The project-os plugin hooks `AbovePromptList`, which hands it every plugin's finished row. A row that is one `segment:*` Box is left out of the band, and the project-os plugin appends that Box to its line, in the band's order. The list sees every row whatever order the plugins were loaded in. A hook on another plugin's row does not: a plugin loaded first, such as one from `CLAUDE_CODE_PLUGIN_DIRS`, answers its own row before the project-os plugin's hooks run (seen live, 2026-11-21).
   - Another plugin draws its segment as the whole of its own row. A segment drawn inside a larger row stays in that row. The other plugin does not look for `project-os:line`, because that Box is not in what its `next(e)` returns.
   - With an older Claude Code that passes every plugin's drawing down one chain, the project-os plugin still takes segments out of the tree beneath its own row and puts its line where the first one stood. With no segment, it returns a column Box holding the tree beneath and then its line.
5. **The tree from `next(e)` is frozen, and the engine's own node must stay in it.** Build a new tree from copies; changing it in place throws, and Claude Code skips the hook. Keep the `{ "type": "engine" }` node where it was. A join that dropped it was not drawn.
6. **A segment that holds a Button stays in its own plugin's row.** Claude Code 2.1.330 refuses a row that carries a Button another plugin drew ("returned a Button it did not draw"), so the project-os plugin moves only a segment made of Boxes and Texts. A plugin answers presses on its own Buttons through `ui.press`, by key.
7. **Each plugin refreshes the band itself**, with `$.ui.invalidate("ui.render")` when its facts change; every row redraws. The project-os plugin also redraws when a segment it took from another row changes or goes away, because its own row is drawn before the list of rows. No hook computes anything slow while drawing.
8. **A fact that cannot be read is left out, never shown as zero.**
9. **The wrong-model warning is not part of the line.** It is a row of its own just above it.
10. **With `PROJECT_OS_NO_LINE` set, there is no line** ("What the plugin does"). The project-os plugin returns the tree beneath unchanged, adding only the warning row below it when there is one. It leaves other plugins' rows as they are, so another plugin's segment is drawn in its own row, as when the project-os plugin is not loaded (rule 4).

## Tests and CI on the status line

The project-os plugin already shows the tests and CI segment above the prompt, in every synced repo, with nothing to configure ("What the plugin does"). A person who also wants it on their Claude Code status line adds it to their own.

**The template never sets `statusLine`.** A `statusLine` in a repo's `.claude/settings.json` replaces the one in the user's own `~/.claude/settings.json`, so a template setting would take away a status line the user built. Wrapping the user's command would mean the sync editing a setting the user owns. So the segment is a script that prints one short line, or nothing, and the user's status line calls it. The sync and `generate-adapters.py` never write `statusLine`.

**Adding it.** Claude Code pipes a JSON description of the session to the status-line command; `test-status.py --segment` reads the repo's folder from it. A status line that is only the segment, in `~/.claude/settings.json`, which prints nothing in a repo without the script:

```json
"statusLine": {
  "type": "command",
  "command": "f=\"$(pwd)/tools/scripts/test-status.py\"; [ -f \"$f\" ] && python3 \"$f\" --segment || true"
}
```

A status-line script of your own calls the same thing and adds its output to what it prints, passing on the JSON it was given: `printf '%s' "$input" | python3 "$dir/tools/scripts/test-status.py" --segment`. The segment reads only `.project-os/runs/latest.json` and `.project-os/ci/latest.json`; it never runs a test or calls GitHub. The formats are in `tools/instructions/TEST-RUNS.md`.

## Project-specific customization

After copying the reference CLAUDE.md, projects should add:
1. A "Role of this repo" section describing the project
2. Any project-specific rules not covered by project-os instructions
3. References to project-specific skills or workflows
