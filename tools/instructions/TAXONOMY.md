---
type: instruction
id: INSTR-TAXONOMY
status: active
owner: group:maintainers
created: 2026-01-27
updated: 2026-10-21
tags: [instructions, taxonomy]
---

# Taxonomy (allowed values)

This file defines default allowed values for common fields so multiple agents/LLMs stay consistent.

Projects may override; if you do, update templates and any automation that assumes these values.

## `kind` (surfaces)

**A surface is a screen unless its `kind` says otherwise.** A `SUR-*` note names the place a person opens, and a check's `area:` names one of them. The name is written once, in the surface note, instead of retyped on every check that touches it — 94 distinct `area:` strings across one repo's 581 checks is what the type exists to end.

- `screen` — a place a person navigates to. **The default**, and the value a new surface note is born with.
- `flow` — a sequence across screens, named because it is tested as one thing
- `subsystem` — a behaviour with no single screen (sync, licensing, physics)
- `surface-less` — the honest answer where a check is about the record, the build or the repo rather than the product

`subsystem` and `surface-less` are for a check that has no screen. They are not a place to file a screen that was hard to name.

### The four rules (project-os-dev ADR-0044)

The first large corpus built its surfaces by merging test categories, so its release test sheets name "Hardware", which spans five screens, and never name the screen a person opens. These four rules are what that cost. They are stated here and nowhere else.

1. **A state is not a surface.** Data-only mode, the pacer switched on and the FREE tier are states of a screen; the screen is the surface. your-trainer's equipment panel in data-only mode is the equipment panel, not a second surface. Where a screenshot tool captures a state separately, its key maps to the surface plus the state — `gallery` below.
2. **A dialog, sheet or panel is a child surface.** It gets its own `SUR-*` note with `parent:` naming the screen it opens from, and a check about the dialog names the dialog. your-trainer's HR-zone interval sheet is a child of the ride cockpit.
3. **A check that crosses several screens names their parent screen.** Where the screens share no parent, the check names the screen it starts on. A check that opens Workouts and then rides in the cockpit names whichever of the two it starts on.
4. **A screen placed differently per platform is still one surface.** The equipment panel sits on the Workouts screen on Android and inside an Equipment Hub on iOS. One `SUR-*` note covers both, and its "What it is" paragraph says where each platform puts it.

**The 12 to 15 surface target applies to top-level screens only** (project-os-cockpit FEAT-0130). Children — dialogs, sheets, panels, sections — sit under their parent and do not count toward it.

## `gallery` (surfaces)

A surface note lists the screenshot keys that capture it, so a release test sheet can show the screen as it was at the last release beside the screen as it is now:

```yaml
gallery: [equipment-hub, "equipment-hub-dataonly:data-only"]
```

Each entry is a capture key, or `key:state` where that key captures the screen in one state. The keys are whatever the repo's own gallery command produces; where the release test sheet looks for the image files is `TESTING.md`, "The release test", rule 2.

## `status` (surfaces)
The allowed values are stated in `STATUSES.md`, `[[surface]]`, which the validator reads.

## `owner` (all notes)
See `OWNERSHIP.md` for allowed formats and the canonical registry.

## `severity` (issues)
- `low`, `medium`, `high`, `critical`

## `priority` (requirements)
- `low`, `medium`, `high`

## `order` (phases)
Positive integer sort order for roadmap sequencing.

## `effort` (tasks)
- `XS`, `S`, `M`, `L`, `XL`

## `likelihood` (risks)
- `low`, `medium`, `high`

## `impact` (risks)
- `low`, `medium`, `high`

## `component` (issues)
Project-defined free text label, but keep it stable. Examples:
- `docs`, `build`, `tests`, `tooling`, `runtime`, `ui`, `api`

## `kind` (tests) — removed (ADR-0034)
- There is no `kind` field. `command:` answers who runs a test: present, the runner; absent, a person (`../../docs/__templates__/SCHEMAS.md`, `test.md`).

## `level` (tests)
- `unit`, `integration`, `system`, `e2e`, `acceptance`
- **`acceptance` is the discriminator of the merged type (ADR-0031)**: a test at this level is the thing a person tests by hand — it rests at `status: active`, its verdict is in the release ledger ("Acceptance outcomes (the ledger's vocabulary)" below), and it carries the acceptance fields below. Everything else on the scale is executable. The field has always been here; since ADR-0031 it carries the distinction the retired `check` type used to.
- A test moves along the scale rather than between types; how a manual check becomes automated is stated once in `TESTING.md`, "When to create", rule 3. (`covered_by:` was removed with the ledger model; `SCHEMAS.md`, "Acceptance fields".)

## `scope` (tests)
- `feature`, `system`

## `needs` (tests)
- `network`, `simulator`, `emulator`, `device`, `hardware`
- Optional, a list, on a test with a `command:`: what the command needs beyond the commit. `network` is a live service or website; `simulator` an iOS simulator; `emulator` an Android emulator; `device` a connected phone or tablet; `hardware` anything else on the desk, such as a trainer or a heart-rate strap. The pre-push run skips a note whose needs meet `prepush.skip_needs`, `[network]` by default, and every other run ignores the field (`SNAPSHOT.md`, `prepush`; project-os-dev FEAT-0043). The validator refuses any other value (TEST-NEEDS).

## Acceptance outcomes (the ledger's vocabulary)

The verdict on an acceptance test is **an event in a per-release, single-platform ledger**, not a field on the note (ADR-0037). It is a fact about *(check × platform × release)* and a scalar cannot hold a three-tuple — measured before deciding: 579 of `your-trainer`'s 581 acceptance notes carried no platform at all, while every one of its 513 passes was earned on Android.

| result | means | gate | survives the seal |
|---|---|---|---|
| `pass` | tested, and it held | clears | yes, until invalidated |
| `partial` | some clauses hold, some do not | clears | yes, until invalidated |
| `na` | **cannot apply here** — no such surface on this platform | clears | yes, until invalidated |
| `excused` | **not done this cycle, by decision** — out of scope, low risk, no time | clears | **no — expires with its release** |
| `blocked` | **could not be run right now** — rig down, device unavailable | **blocks** | no |
| `question` | tested, and the *check* is not understood | **blocks** | no |
| `fail` | tested, and it failed | **blocks** | no |
| *(no entry)* | nobody has run it on this platform | **blocks** | — |

A ledger entry stores its result under the key `result`. An entry written before 2026-09-27 stores it under `mark`, and every reader accepts both for good, because a sealed ledger is never rewritten (project-os-dev ADR-0050).

An entry's `method` says how the result arrived: `manual`, `automated`, `migration`, or `ride` for a result an app recorded while a person ran the release test in it. A `ride` entry names the `build` it was earned on (`docs/releases/ledgers/README.md`; project-os-dev ISS-0109).

**Every result but `pass` is refused without a reason.** A check that clears the gate without being run, or blocks it after being run, is a claim about the release; the claim carries its evidence or it is refused.

**"Not run" is three answers, not one, and only two of them clear.** `na` and `excused` are *decisions* somebody made about this release; `blocked` is an *accident* that will be gone next week, and a gate that clears because the rig was down clears on whatever happens to be broken that day.

**`na` and `excused` differ in exactly one property and it is the one that matters: whether the exception comes back.** `na` is about the check and the platform, so re-asking it every release is the maintained-matrix failure this design removes. `excused` is about the check, the platform **and this release** — and a field on a note cannot hold *"expires with its release"* at any price, which is how ADR-0029's per-release exception silently became permanent when its mark moved from `[!]` to `[-]`.

**There is no "not yet tested" value.** You do not record that you did not do something: no entry for a platform means owed on that platform, so adding a platform makes every check immediately owed there with no schema change and no backfill.

**An invalidation is an event, not a result.** `{check, invalidated_by, date}` placed after the verdict it overtakes — which is why `rerun` is not in this table.

### Legacy values, read forever and never written

Two earlier vocabularies stay **readable** so that a repo mid-migration keeps working; neither is current, and nothing writes them.

| era | values |
|---|---|
| ADR-0029 — [Minimal's alternate checkboxes](https://minimal.guide/checklists) | `" "` `x` `/` `-` `!` `?` |
| ADR-0034 — the same distinctions as words | `todo` `done` `incomplete` `canceled` `important` `question` `rerun` |

The mapping into the ledger is `done`→`pass`, `incomplete`→`partial`, **`canceled`→`na` (never `excused`)**, `important`→`fail`, `question`→`question`, `todo`→*no entry*, `rerun`→*an invalidation*.

`canceled` gets a written rule because one old value has two successors: a migration that guessed would either make a permanent exception expire or make a per-release one permanent. `na` is right for a backfill — nothing in the old field said which release it belonged to, and `excused` is precisely the value that claims one.

**`mark:` is not `status:`.** An acceptance test's lifecycle is `status:` — it rests at `active`, and `retired` is terminal. Its verdict is not on the note at all. That is what keeps it outside the runner-only rule, the independent-review gate and the `Run` obligation — see `STATUSES.md` `[[test]]`.

## `check` — retired (ADR-0031)

**There is no `check` type.** An acceptance check is a `[[test]]` at `level: acceptance`; a note that carried `type: "[[check]]"` was migrated, keeping its old id as an alias.

*(This heading read "`check` versus `level: acceptance` on a test — Both exist and they are not the same thing…" until 2026-08-19. It survived ADR-0031 by nobody reading past the mark table, and was then copied into two more repos by the same sync that was fixing [[ISS-0217]]. The ISS-0218 drift check reads the mark TABLE and cannot see prose, which is why this one needed a person.)*
