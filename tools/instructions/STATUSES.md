---
type: instruction
id: INSTR-STATUSES
status: active
owner: group:maintainers
created: 2026-01-27
updated: 2026-09-03
tags: [instructions, statuses]
---

# Status taxonomies and transitions

**This file is the single normative source for item state**: allowed values, the gate on each terminal transition, and who writes the value. Other documents link here and none restates these rules. Reason: a rule in two files is amended in one and left wrong in the other (ISS-0006; project-os-dev ADR-0024).

## The contract at a glance

| Type | Terminal | Gate on reaching terminal | Who writes the status |
|---|---|---|---|
| `task` | `done` | linked tests `passing`; parent gates apply | agent, at close-out |
| `issue` | `fixed` | linked tests `passing` and not stale | agent, at close-out |
| `feature` | `done` | every task scope-resolved (`done`/`cancelled`/`superseded`); linked tests `passing`; every requirement naming it has resolved criteria | agent, at close-out |
| `requirement` | `implemented` | every acceptance criterion ticked-with-evidence or reconciled; never gated on tests (ADR-0007) | agent, at feature close-out |
| `phase` | `done` | every exit criterion ticked-with-evidence or reconciled (PHASE-BOXES); every note naming it in `phase:` scope-resolved (PHASE-CHILDREN) | agent |
| `test` | `passing` / `failing`, or `retired` | — | the author, and only for a manual test, which carries `last_verified:` and goes stale. A test carrying a `command:` holds no verdict (project-os-dev ADR-0025, after cockpit ADR-0038) |
| `test` at `level: acceptance` | `retired` | — | agent or human; it rests at `active` and the verdict is in the release ledger, not on the note (see `[[test]]`) |
| `risk` | `closed` | — | agent |
| `release` | `released` | release verification | agent |
| `change` | `merged` | — | agent |
| `adr` | `accepted` / `superseded` | — | human decision |

Which snapshot fields are derived from the notes, and by what, is `LIFECYCLE.md`, "Mandatory Automated Documentation" (ADR-0009).

## Two things that are not statuses

- **Blocked-ness** is `depends: [ID]`; an item can be blocked while still `doing`, which a status cannot express.
- **Staleness** is computed from `last_verified:` by the validator; a typed `stale` would reintroduce the assertion problem ADR-0010 removed. A manual verification goes stale after **90 days**, which a repo overrides with `verification.staleness_days` in `SNAPSHOT.yaml`.

## Grandfathering

Items already violating a gate when it was promoted to error are listed by ID in `tools/GRANDFATHERED.yaml` and report as warnings; everything else errors. There is no date-based exemption, because an `updated:`-date heuristic re-arms on every edit (ISS-0007, ADR-0011).

**After a rule's promotion date, a finding the repo already had warns and a new one is an error.** At a commit, at a push and in CI, a finding listed for the rule under `old:` in `tools/GRANDFATHERED.yaml` prints as a warning. Any other finding of that rule is an error. In the release check, `bash tools/scripts/validate-docs.sh --release`, every finding of the rule is an error. An item listed under `gates:` warns everywhere, the release check included.

The `old:` list is the findings the repo had when the date passed. The pre-commit hook writes it with `python3 tools/scripts/grandfather.py --old`, once per rule, and never adds to it; delete an entry when its finding is cleared. Until a rule has a list, all its findings warn and the validator says how to write one. Reason: on 2026-12-17 nine rules reached their dates, and the validator failed in 11 of 27 repos where nobody had changed anything, so the pre-commit hook refused every commit there (project-os-dev TASK-0231, TASK-0234).

A waiver past its `waiver_expires:` is an error only in the release check, and a warning everywhere else. So is a linked manual test at `passing` whose `last_verified:` is past the staleness window. Each is a date passing on a note that already existed, so it is never new.

---

If a project needs different states, update this file and the templates in `../../docs/__templates__/`. `done`/`closed`/`cancelled`/`declined` **resolve** an item's place in its parent's scope; `deferred` does not ("Deferral and re-adoption" below).

## `[[task]]`
- Allowed: `backlog`, `doing`, `done`, `deferred`, `cancelled`, `superseded`
- Typical transitions:
  - `backlog` → `doing` → `done`
  - `backlog` → `deferred` (descoped and parked; see "Deferral and re-adoption") or `cancelled` (will not be done)
  - `deferred` → `backlog` (re-adopted)
  - any → `superseded` (absorbed into a successor; link it with `superseded_by:`)

## `[[issue]]`
- Allowed: `triage`, `open`, `fixed`, `declined`, `deferred`
- Typical transitions:
  - `triage` → `open` → `fixed`
  - `fixed` → `open` (regression; git holds the history and the note records why, so there is no `reopened`)
  - `triage`/`open` → `declined` (deliberate no-action, keep the note) or `deferred` (descoped and parked)
  - `deferred` → `open` (re-adopted)
- **`fixed` is the single terminal status.** There is no `fixed` → `closed` second step; verification lives in linked `[[test]]` notes, where it carries evidence (ADR-0008).

## `[[feature]]`
- Allowed: `backlog`, `planned`, `doing`, `review`, `done`, `deferred`, `cancelled`, `superseded`
- Typical transitions:
  - `backlog` → `planned` → `doing` → `review` → `done`
  - `backlog`/`planned` → `deferred` (descoped and parked) or `cancelled` (will not be built)
  - `deferred` → `planned` (re-adopted)
  - `done` → `superseded` (replaced by a newer feature; link the successor)
- **A feature may not reach `done` while a requirement naming it in `implements:` has an unresolved acceptance criterion** (ADR-0007, validator FEATURE-REQ), unless that requirement is descoped.
- **A feature may not move to `doing` while a requirement it implements is still `draft`**; approve the requirement first (`../skills/feature-scaffold/SKILL.md`, step 7 "Requirement approval gate"). Reason: implementation works against agreed criteria, not against a draft.

## `[[phase]]`
- Allowed: `planned`, `active`, `done`, `deferred`, `superseded`
- Typical transitions:
  - `planned` → `active` → `done`
  - `planned` → `deferred`
  - any → `superseded` (scope absorbed into a successor; link it with `superseded_by:`)
- **A phase may not be `done` or `superseded` while a note naming it in `phase:` is unresolved** (validator PHASE-CHILDREN): tasks, issues, requirements, features and risks all count, and `deferred` does not resolve a child. Reason: the common failure is a child left pointing at a closed phase after its feature moved on.
- **A phase may not be `done` with an unticked exit criterion** (validator PHASE-BOXES); tick each with evidence or mark it `- [~]` with the reason it was cut. No `## Exit Criteria` section, or zero boxes, fails the same gate. Reason: a phase closed without its criteria is the assertion problem ADR-0010 removed from tests. `superseded` phases are exempt.

## `[[requirement]]`
- Allowed: `draft`, `approved`, `implemented`, `retired`, `deferred`, `cancelled`, `superseded`
- **`implemented` is terminal** (ADR-0007), gated on acceptance criteria alone and never on linked tests. There is no `verified` status; verification lives in `[[test]]` notes and the per-criterion evidence.
- Typical transitions:
  - `draft` → `approved` → `implemented`
  - `approved` → `implemented` is set at **feature close-out** (`../skills/close-out/SKILL.md`, step 3 "Requirement advancement"). A requirement left at `draft`/`approved` after its feature is terminal is a validator error (REQ-STALE); a cancelled or superseded feature supersedes or cancels its requirement instead.
  - `implemented` requires every acceptance criterion **ticked with evidence or reconciled** (validator REQ-BOXES).
  - `implemented` → `retired`
  - `draft`/`approved` → `deferred` (descoped and parked) or `cancelled`
  - `deferred` → `draft` (re-adopted)
  - any → `superseded` (replaced by a newer requirement; link the successor)
- **Ownership:** `implements:` names at most one feature (ADR-0007); two is a validator error, zero is permitted.

## `[[risk]]`
- Allowed: `open`, `closed`
- Typical transitions:
  - `open` → `closed`
- Mitigation progress is tracked in `mitigation_tasks:` and the note body, not as a status (ADR-0008).

## `[[workflow]]`
- Allowed: `draft`, `active`, `deprecated`
- Typical transitions:
  - `draft` → `active` → `deprecated`

## `[[change]]`
- Allowed: `merged`, `reverted`

## `[[adr]]`
- Allowed: `proposed`, `accepted`, `superseded`
- Typical transitions:
  - `proposed` → `accepted`
  - `accepted` → `superseded`
- A decision that is not taken is deleted or superseded, not marked `rejected`; a rejected proposal worth keeping is the alternative it lost to, and ADRs carry `alternatives:` (ADR-0008).

## `[[design]]`
- Allowed: `draft`, `proposed`, `accepted`, `implemented`, `superseded`, `cancelled`
- Typical transitions:
  - `draft` → `proposed` (offered for review)
  - `proposed` → `accepted` → `implemented`
  - `proposed` → `cancelled` (abandoned without a replacement)
  - any → `superseded` (a later design replaces it; link it with `superseded_by:`)
- Every value here already existed in the vocabulary; a new type is not a reason to add statuses (ADR-0008).
- `implemented` means the design still describes the built surface; `superseded` means a newer design took over. How designs link, revise and supersede each other is `TRACEABILITY.md`, "`[[design]]` links".

## `[[test]]`
- Allowed: `draft`, `active`, `ready`, `passing`, `failing`, `retired`
- Typical transitions:
  - `ready` → `passing` / `failing`
  - `failing` → `passing` (after a fix)
  - `draft` → `active` → `retired` (the acceptance lifecycle, below)
  - anything → `retired` (the subject is gone, or the test was folded into another)
- `ready` means defined but not yet executed: the state a test note is created in.
- **`passing`/`failing` belong to manual tests only.** A test with no `command:` records a verdict, carries `last_verified:` and goes stale; a stale test does not satisfy the verification gate. **A test with a `command:` records no verdict**: not `ready`, not `passing`, not `failing`, and no `last_run:` or `exit_code:` (project-os-dev ADR-0025, after cockpit ADR-0038). CI is the verdict. See `command:` in `SCHEMAS.md`.
- **`retired` is the only removal** (`TESTING.md`); deleting a test is forbidden by `LIFECYCLE.md`.

### `level: acceptance` — the acceptance half of the type

An acceptance test is a `[[test]]` at `level: acceptance`: the thing a person tests by hand. Three rules apply to it and nothing else:

- **It rests at `active`, and its verdict is not on the note**: a release test records a dated event in the release ledger, per check, platform and release (`TAXONOMY.md`, "Acceptance outcomes (the ledger's vocabulary)"; ADR-0037). Reason: the verdict rules, the review gate and the `Run` obligation are keyed on `passing` and `ready`, so they never engage for a suite of hundreds of self-re-arming rows.
- **Adding a `command:` makes it automated** (`TESTING.md`, "When to create", rule 3).
- **It carries no completeness gate of its own**: nothing is blocked by an acceptance test being `draft`.

The retired `check` type is `TAXONOMY.md`, "`check` — retired".

## Deferral and re-adoption

`deferred` means out of the current parent's scope and still wanted later. It never satisfies completeness: a parent whose scope list holds a deferred item cannot reach a terminal status (validator DEFER checks). Deferring is a **descoping operation** (ADR-0005; procedure in `../skills/status-transition/SKILL.md`):

The steps, and re-adoption, are in `../skills/status-transition/SKILL.md` ("Deferral procedure", "Re-adoption"). Two status facts belong here: a deferred item is never pruned from the snapshot, and re-adoption sets the non-parked status for its type (`backlog`/`open`/`draft`/`planned`).

## `[[release]]`
- Allowed: `draft`, `released`, `reverted`, `abandoned`
- Typical transitions:
  - `draft` → `released` (`draft` covers prepared and verified, not yet live; `../skills/release-verification/SKILL.md`)
  - `draft` → `abandoned` (prepared, and it will not ship; requires a reason, and keeps the note — it is the only record of why that version number was skipped. Name the successor in `superseded_by:` when one exists. The version stays taken: reusing it would erase the skip.)
  - `released` → `reverted` (rollback; keep the note and link the successor release)

## `[[plan]]`
- Allowed: `draft`, `active`, `done`, `superseded`
- A plan's status follows its feature and is advanced at close-out: `active` while building, `done` when the feature closes, `superseded` if the delivery sequence was replaced.
- Plans carry no `id:`; a `PLAN-FEAT-0012` id would resolve to `FEAT-0012` in the ID parser. They are found by `type: [[plan]]` (validator PLAN-ID; PLAN-STATE checks their status).

## `[[reference]]`
- Allowed: `active`, `deprecated`

## `[[surface]]`
- Allowed: `active`, `retired`, `superseded`
- A surface is not *done*: it exists until the product stops having it. `retired` says the place is gone; `superseded` says another surface took it over, named in `superseded_by:`.
