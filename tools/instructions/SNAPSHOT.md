---
type: instruction
id: INSTR-SNAPSHOT
status: active
owner: group:maintainers
created: 2026-01-27
updated: 2026-09-04
tags: [instructions, snapshot]
---

# Snapshot rules (`../../SNAPSHOT.yaml`)

`../../SNAPSHOT.yaml` is the canonical, machine-readable active-context snapshot for agents/LLMs.

## Goals
- Enable another agent to resume work from **one file** (the snapshot) and jump to the right notes via `file`.
- Make state transitions explicit (status changes, focus changes, relationships).
- Avoid forcing humans to read the snapshot: human-facing views are the notes and Bases views.

## Required top-level keys
- `version` (int): Schema version (bump only when breaking changes are made).
- `updated` (timestamp string): Last update time.
- `project` (object): Project metadata (name/summary/repo root).
- `team` (object, optional): Team model listing members and the tool adapter each uses ("Team model" below).
- `retention` (object): Retention policy for keeping the snapshot small (optional but recommended).
- `counters` (object): Highest allocated IDs per type (used for new ID allocation).
- `focus` (object): Current in-flight IDs and active phase (empty strings if none).
- `items` (object): Canonical state for each tracked item type.
- `releases` (object, optional): Lightweight latest-release context (`releases.latest`, `releases.history`) for agents; full history stays in `REL-*` notes. Ships commented out in the template and is uncommented at the first release by `../skills/release-verification/SKILL.md`.
- `ci` (object, optional): `ci.suite_command` is the one command CI runs instead of every `TST-*` `command:` (`HOOKS.md` HC-009). Declare it where the test notes carry filtered commands that the suite already covers, e.g. `suite_command: "./gradlew test --rerun-tasks"`. Absent means CI runs every command.
- `prepush` (object, optional): what the pre-push hook's run does (`HOOKS.md` HC-009). `suite_commands` is a list of commands it runs, once each, in place of every `TST-*` `command:`; declare the fast suites that cover the notes, such as each platform's unit tests. `budget_minutes` bounds the whole run, 15 by default; what it cuts is skipped, not failed. `skip_needs` lists the `needs:` values whose notes it skips, `[network]` by default (`TAXONOMY.md`, `needs`). Every key is optional, and only `run-tests.py --pre-push` reads the block, so CI and a run by hand are unchanged.
- `metrics` (object): Derived counts (optional but recommended).

## Required `items.*` collections
The snapshot should contain (at least) these collections:
- `items.features`
- `items.phases`
- `items.tasks`
- `items.issues`
- `items.requirements`
- `items.risks`
- `items.tests`
- `items.workflows`
- `items.changes`
- `items.decisions` (ADRs)
- `items.releases`

Projects may add collections (e.g. `epics`, `milestones`) if rules are documented and applied consistently.

## Focus object
The `focus` object tracks the current work context:
- `focus.phase` (PHASE ID, integer, or empty string): the active development phase; which form to use is `../../docs/PHASES.md`.
- `focus.feature` (string): Currently active feature ID (or empty string).
- `focus.task` (string): Currently active task ID (or empty string).
- `focus.issue` (string): Currently active issue ID (or empty string).
- `focus.note` (string, optional): what is in flight and what comes next, in at most two sentences. Anything longer belongs in the active task or issue note's own sections, which is where a reader looking for the detail already goes. The snapshot is the first file every session loads, so a paragraph here is paid for on every session.

When phase-gated development is used, the rules are in `LIFECYCLE.md`, "Phase alignment (optional gating)"; keep `focus.phase` aligned with `items.phases.<PHASE-ID>` when phase notes are used.

## Required fields per item (minimum)
Each item entry must include:
- `file` (string): Repo-relative path to the canonical note (e.g. `docs/issues/ISS-0001-...md`).
- `title` (string): Short human title (no ID), at most twelve words. The sync script derives it from the note's `title:` (ADR-0018), so this is a limit on note titles: a title that needs more words is a summary, and the summary goes in the note body.
- `status` (string)
- `owner` (string)

Then type-specific fields, for example:
- Phase: `order`, `goal`, `features` (FEAT IDs), `requirements` (REQ IDs), `tasks` (TASK IDs), `issues` (ISS IDs)
- Feature: `goal`, `phase` (optional), `requirements` (REQ IDs), `tasks` (TASK IDs, current scope), `deferred` (TASK IDs descoped out of scope), `issues` (ISS IDs), `workflows` (WF IDs), `release`. A feature does not list its tests: the link is the test's `covers:`, in one direction (ADR-0032, `SCHEMAS.md`)
- Task: `parent` (FEAT/ISS ID; empty while `deferred`), `origin` (former parent while parked), `phase` (optional, inherit from parent; required forward home while `deferred`), `effort`, `due`, `depends`, `blocks`, `related`
- Task: (verification) `tests` (TST IDs) when applicable
- Issue: `severity`, `component`, `phase` (optional), `features` (FEAT IDs), optional `tasks` (TASK IDs), optional `tests` (TST IDs)
- Requirement: `priority`, `scope`, `phase` (optional), `features` (FEAT IDs), `verifies` (paths/links), optional `tests` (TST IDs)
- Risk: `likelihood`, `impact`, `related` (IDs), optional `mitigation_tasks` (TASK IDs)
- Test: `scope`, `level`, `entrypoint`, `covers` (what it verifies), `requirements` (REQ IDs), optional `issues`/`tasks` (IDs), optional `artifacts`
- Workflow: `entrypoints` (paths), optional `inputs`/`outputs`
- Change: `commit`, `pr`, `issues` (ISS IDs), `features` (FEAT IDs)
- Decision (ADR): `decision`, `context`, `supersedes`, `superseded`, `related` (IDs)
- Release: `version`, `tag`, `date`, optional `platform`, `features` (FEAT IDs), `changes` (CHG IDs), `tests_verified` (TST IDs), `previous_release`

The `goal` and `note` prose on any item is at most two sentences each, and the longer text goes in the note's own Goal or Notes section. `note` is curation the sync script leaves alone; `goal` is derived from the note's `goal:` field where one exists (`LIFECYCLE.md`, "Mandatory Automated Documentation"), so change it on the note.

## Invariants
- `file` must point to an existing note under `../../docs/`, and the note’s frontmatter `id` should match the snapshot key.
- Status values must be one of the allowed values (see `STATUSES.md`).
- Relationships must be **bi-directionally consistent** where applicable:
  - If an item has `phase: PHASE-0001`, `items.phases.PHASE-0001` should list that item under the appropriate collection when phase notes are used.
  - If a task `parent: FEAT-0001`, that feature’s `tasks` must include the task ID.
  - If an issue lists `features: [FEAT-0001]`, the feature should list the issue under `issues` (unless intentionally omitted).

## Metrics (`metrics.counts`)

`metrics.counts` values are **computed, not hand-maintained**: `tools/scripts/sync-snapshot.py` derives them from the notes at pre-commit, with `counters` and each item's status (`LIFECYCLE.md`, "Mandatory Automated Documentation"), and `bash tools/scripts/validate-docs.sh --fix-metrics` rewrites the block on demand when it has drifted. Definitions (only keys present in the repo's `metrics.counts` are checked):

- `features_total` / `features_done`: all `FEAT-*`; done = status `done`.
- `phases_total` / `phases_done`: all `PHASE-*`; done = status `done`.
- `tasks_total` / `tasks_done`: all `TASK-*`; done = status `done`.
- `tests_total` / `tests_passing` / `tests_failing`: all `TST-*`; by status `passing` / `failing`.
- `tests_executable` / `tests_manual`: `TST-*` with a `command:`, and without one; together they are `tests_total`. Acceptance checks are left out of every test count.
- `waivers_outstanding`: items whose note or snapshot entry carries a `verification_waiver`.
- `issues_open`: `ISS-*` with status `open`; `issues_triage`: status `triage`. The two are disjoint, and together they are the outstanding set — since ADR-0008 merged `closed` into `fixed`, `fixed` is terminal and correctly excluded. (Before the merge, `fixed` meant "implemented, not verified" and 313 issues fleet-wide sat in it counted by nothing; that limbo is what ISS-0008 reported, and removing the state resolved it rather than widening the metric.)
- `tasks_deferred` / `issues_deferred`: `TASK-*` / `ISS-*` with status `deferred` (parked work stays visible; see `STATUSES.md`, "Deferral and re-adoption").
- `risks_open`: `RISK-*` with status `open`.
- `releases_total`: all `REL-*`; `decisions_total`: all `ADR-*`.

## Team model (optional)
`team.members` lists each participant with the tool adapter they use (`id`, `tool`, `adapter`). It is descriptive context for agents, not coordination state: project-os deliberately holds no `session`, `claimed_by`, `claim_started`, or heartbeat fields — multi-agent coordination belongs to the tool's native orchestration (Agent Teams, Codex parallel runs). Handoff and recovery run off the snapshot, notes, and git instead; see `HANDOFF.md`.

## Update rules (agent behavior)
- When the snapshot is updated in the lifecycle is stated once in `LIFECYCLE.md` ("Preflight" and "Close-out"); which fields are derived and which are curated is in its "Mandatory Automated Documentation".
- Record handoff context in the item notes (`HANDOFF.md`), not in snapshot claim fields.

## Retention policy (active + recent)
The snapshot is not a full historical database.

Recommended approach:
- Keep **active** items in `items.*`:
  - tasks: anything not `done`
  - issues: anything not `fixed`
  - features: anything not `done`
  - risks: anything not `closed`
  - requirements: keep `approved` requirements that still matter for current work, retire when obsolete
  - `deferred` items of every type are **active** and never pruned (`STATUSES.md`, "Deferral and re-adoption"); parked work that leaves the snapshot is lost work.
- Keep **recent** changes only in `items.changes` (e.g. last 10–50), and rely on `../../docs/changes/` notes for history.
- Keep **all history in notes** (issues/tasks/features/changes/ADRs remain in `../../docs/**` even if removed from the snapshot).

If you remove an item from the snapshot, do not delete its note; the note is the archive.
