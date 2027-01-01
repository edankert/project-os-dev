#!/usr/bin/env python3
"""project-os docs validator.

Mechanically enforces the invariants that QUALITY.md, SNAPSHOT.md, and
TRACEABILITY.md define by convention:

  1. SNAPSHOT.yaml parses and has the required top-level keys.
  2. Every items.*.<ID> entry points at an existing note file whose
     frontmatter id/status/type agree with the snapshot.
  3. Status values are within the allowed taxonomy (STATUSES.md).
  4. Counter integrity: no allocated ID (snapshot or note) exceeds its
     counter in SNAPSHOT.yaml.
  5. Link-graph integrity: every ID referenced from snapshot relationship
     fields or note frontmatter resolves to a snapshot item or a note file.
  6. Verification invariant: no item may hold a terminal status
     (task done, issue fixed, feature done) unless
     every linked TST-* is status: passing — or the note carries an explicit
     recorded waiver (frontmatter key: verification_waiver).
  7. Deferral invariants (STATUSES.md "Deferral and re-adoption"): deferred
     never resolves scope — a feature's tasks: list may not contain deferred
     IDs; deferred items need a forward home (phase), deferred tasks need
     origin provenance and no parent, and deferred notes may not be pruned
     from the snapshot.
  8. Requirement lifecycle (QUALITY.md; close-out "Requirement advancement";
     ADR-0007): a requirement whose implementing feature has reached a terminal
     status (done/cancelled/superseded) may not sit at draft/approved
     (REQ-STALE); features should not implement against a draft requirement
     (REQ-PREMATURE); `implemented` is terminal and must carry one ticked-or-
     reconciled acceptance criterion per criterion of record (REQ-BOXES);
     `implements:` names at most one feature (REQ-OWNER); and a feature may not
     be done while a requirement naming it has unresolved criteria
     (FEATURE-REQ).
  9. Reverse links (PARENT-BACKLINK): a task or issue naming a feature as
     `parent:` is named back by that feature in `tasks:` / `fixes:` / `issues:`.
     A relationship declared on one end only is invisible to every other gate.
     Its companion SNAPSHOT-MEMBERSHIP checks the other copy of the same list:
     `items.features.*.tasks` must agree with the feature note's `tasks:`.
 10. Phase closure (STATUSES.md `[[phase]]`): a phase that is done/superseded has
     no unresolved note naming it in `phase:` (PHASE-CHILDREN), and a done phase
     has every exit criterion ticked-with-evidence or reconciled (PHASE-BOXES).
     The table of statuses that count as resolved is itself checked against the
     allowed taxonomy, so a rename cannot land in one table and not the other
     (STATUS-TABLE).
 11. Grandfathering: items already violating a gate when that gate was promoted
     to error are listed in tools/GRANDFATHERED.yaml and report as warnings.
     Everything else errors immediately — there is no date-based exemption.
     A rule in PROMOTIONS warns until its date. After it, a finding the repo
     already had then (listed under `old:` in the same file) warns, and a new
     one is an error; under --release every finding of the rule is an error.

Exit codes: 0 = clean, 1 = violations found, 2 = usage/internal error.

Stdlib only. Uses PyYAML when available; otherwise falls back to a minimal
parser that supports the constrained YAML subset SNAPSHOT.yaml uses
(nested mappings, inline [a, b] lists, dash lists, quoted scalars, comments).
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ID_PREFIXES = ("ADR", "CHK", "DES", "FEAT", "ISS", "PHASE", "REQ", "RISK",
               "REL", "SUR", "TASK", "TST", "WF")
ID_RE = re.compile(r"\b(%s)-(\d{2,})\b" % "|".join(ID_PREFIXES))

COLLECTION_TYPE = {
    "features": {"feature"},
    "tasks": {"task"},
    "issues": {"issue"},
    "requirements": {"requirement"},
    "phases": {"phase"},
    "risks": {"risk"},
    "tests": {"test"},
    "workflows": {"workflow"},
    "changes": {"change"},
    "decisions": {"adr", "decision"},
    "designs": {"design"},
    #: A place in the product a check's `area:` names ([[TASK-0514]]).
    "surfaces": {"surface"},
    "releases": {"release"},
}

# ADR-0008 (as amended 2026-07-25): 64 declared values collapsed to 53. A value
# is deleted iff it had <10 writes fleet-wide AND zero live notes; values with
# zero writes but no alternative destination for a real outcome are kept
# (`failing`, `rolled-back`, `deprecated`). `superseded` was ADDED to task and
# phase — 72 live notes carry `superseded_by:` pointing at a successor, which is
# neither `done` (never shipped) nor `cancelled` (not abandoned).
ALLOWED_STATUS = {
    "task": {"backlog", "doing", "done", "deferred", "cancelled", "superseded"},
    "issue": {"triage", "open", "fixed", "declined", "deferred"},
    "feature": {"backlog", "planned", "doing", "review", "done", "deferred", "cancelled", "superseded"},
    "phase": {"planned", "active", "done", "deferred", "superseded"},
    "requirement": {"draft", "approved", "implemented", "retired", "deferred", "cancelled", "superseded"},
    "risk": {"open", "closed"},
    "workflow": {"draft", "active", "deprecated"},
    "change": {"merged", "reverted"},
    "adr": {"proposed", "accepted", "superseded"},
    # A design is proposed, accepted, built, and eventually replaced by its own
    # next revision. Every value here already existed in the vocabulary --
    # `draft` from requirement/workflow/plan, `proposed`/`accepted` from adr,
    # `implemented` from requirement, `superseded`/`cancelled` from most types.
    # ADR-0008 collapsed 64 values to 53; a new type is not a reason to reopen
    # that, and this one adds none.
    "design": {"draft", "proposed", "accepted", "implemented", "superseded",
               "cancelled"},
    #: **A surface is not *done*** ([[TASK-0514]]): it exists until the product
    #: stops having it. `retired` says the place is gone; `superseded` says
    #: another surface took it over. No new vocabulary -- ADR-0008 collapsed 64
    #: values to 53 and a new type is not a reason to reopen that.
    "surface": {"active", "retired", "superseded"},
    # `decision` is an accepted alias for `adr` -- COLLECTION_TYPE has mapped
    # decisions to {"adr", "decision"} all along, but ALLOWED_STATUS never
    # carried the alias. Found by the type-table check added for ISS-0014; one
    # such note exists fleet-wide (your-health ADR-0006, `accepted`, legal either
    # way). Not a dead gate, as ISS-0014 first said -- STATUS-VALUE picked one
    # type out of an unordered set, so it fired by hash seed (6/12 measured).
    # ISS-0015 replaced that pick with a union check.
    "decision": {"proposed", "accepted", "superseded"},
    # ADR-0031 (project-os-cockpit): the `check` type folds into `test`, and
    # `level: acceptance` carries the distinction. Three values became six, and
    # the two additions are what keep the merge safe rather than being a
    # convenience:
    #
    #   `active`  -- where an acceptance test RESTS. It is in neither
    #               REVIEW_SETTLED_STATUSES nor the Run obligation's states, so
    #               a 669-note population reaches neither the review gate nor a
    #               badge. That is the same construction the `check` type used,
    #               kept after the type itself is gone: the gates are keyed on
    #               statuses this population does not hold.
    #   `retired` -- terminal, and the only removal (TESTING.md: "Nothing
    #               removes a check"). It also closes
    #               ISS-0178, which sat `deferred` because a test whose subject
    #               was deleted had no honest status: leave it `passing` and it
    #               claims to verify a deleted surface; delete it and
    #               LIFECYCLE.md forbids that.
    #
    # `draft` joins for symmetry with the type it absorbed; every one of the
    # three already existed elsewhere in the vocabulary, which is the bar
    # `check` itself was held to.
    "test": {"draft", "active", "ready", "passing", "failing", "retired"},
    # RETIRED by ADR-0031 -- the `check` type folded into `test` at
    # `level: acceptance`. The row survives only so that a repo which has not
    # yet run the merge migration still validates: eight of the twelve repos
    # carry no checks at all, and the three that did are migrated. Remove it
    # once no `type: "[[check]]"` note exists in any repo the template serves.
    #
    # The construction it protected is preserved on the merged type and
    # asserted by ACCEPTANCE-STATUS rather than left implicit: the gates are
    # keyed on statuses an acceptance test does not hold.
    "check": {"draft", "active", "retired"},
    # `abandoned` is a release that was prepared and will not ship. The state
    # existed before the word did: `your-trainer`'s REL-0013 held v2.1.7 at
    # `draft` for 23 days (created 2026-08-16, measured 2026-09-08) with
    # `superseded_by:` naming its successor, so
    # every surface that counts open releases counted it and every reader had
    # to work out from the successor link that it was over. Terminal, and the
    # note is kept deliberately -- it is the only record of why a version
    # number was skipped.
    "release": {"draft", "released", "reverted", "abandoned"},
    # `plan` is consumed by validate_plan_notes through load_allowed_status(). It
    # belongs in the defaults like every other type: without it, a repo whose
    # STATUSES.md lacks a `[[plan]]` section gets an empty allowed set and
    # PLAN-STATE flags every plan it finds (STATUSES.md `[[plan]]`).
    "plan": {"draft", "active", "done", "superseded"},
    # Standing material -- a directory signpost, an API description, the
    # glossary. Neither has a lifecycle: it is current, or it is deleted. These
    # tables state what the corpus already writes rather than inventing a
    # vocabulary (ISS-0124). Measured across all twelve fleet repos, 2026-08-14:
    #
    #   reference  206 `active`, 14 with no status
    #   glossary    10 `active`, 0 with anything else
    #
    # One value each, and that single value carries information: it is the
    # difference between "somebody maintains this" and a field left behind.
    "reference": {"active", "deprecated"},
    "glossary": {"active"},
}

#: Types whose notes legitimately carry NO `status:` at all (ISS-0124).
#:
#: One member, because one is what the fleet has. `glossary` was in this set for
#: about ten minutes on the strength of a guess, and the check's first run
#: reported project-os's own GLOSSARY.md carrying `status: active` -- so it moved
#: to ALLOWED_STATUS above. `dashboard` was in it too and came out: it exists
#: only as a template, which this walk excludes, so listing it would be a rule
#: about a note that does not exist.
#:
#: A type here MAY be absent from ALLOWED_STATUS. What it may not be is
#: *unknown*, which is the condition STATUS-TYPE reports.
STATUS_FREE_TYPES = frozenset({"architecture"})

#: Statuses that resolve a child's place in its phase's scope (PHASE-CHILDREN).
#:
#: Module-level, and deliberately sitting next to ALLOWED_STATUS: this is the
#: SECOND status table in this file, and that is what made ISS-0011 possible.
#: ADR-0012 renamed the issue value `wont-fix` -> `declined` and its consequence
#: list named ALLOWED_STATUS but not this table, so the gate went on resolving on
#: a value no issue can hold while refusing the one it can. Nothing caught it:
#: the table was a local inside the check function, reachable by no test, and all
#: ten repos kept validating green. `validate_status_tables` below is the guard.
#:
#: `deferred` is unresolved on purpose (STATUSES.md, "Deferral and re-adoption"):
#: parking an item does not close the phase that owns it. Re-home a deferred item
#: to the phase that will carry it -- usually PHASE-999 -- and the gate is
#: satisfied by the relationship rather than by the word.
PHASE_RESOLVED = {
    "task": {"done", "cancelled", "superseded"},
    "issue": {"fixed", "declined"},
    "requirement": {"implemented", "retired", "cancelled", "superseded"},
    "feature": {"done", "cancelled", "superseded"},
    # STATUSES.md says "a note naming it in `phase:`", so a risk parked on a
    # closed phase counts too -- an open hazard is not resolved by the phase
    # that raised it closing. Omitting risks made the gate narrower than its
    # own prose (found in independent review of CHG-20260726).
    "risk": {"closed"},
}
#: Phase statuses that close a phase, and so arm PHASE-CHILDREN against it.
#:
#: Hoisted by the ISS-0011 commit and then left out of FLAT_STATUS_TABLES --
#: found in independent review of that commit (ISS-0012). Renaming `done` here
#: and nowhere else left --self-check green while PHASE-CHILDREN silently
#: stopped firing: the ISS-0011 failure mode, reintroduced by the fix for it.
CLOSED_PHASE_STATUSES = ("done", "superseded")

#: Requirement statuses meaning "no longer in scope", so FEATURE-REQ skips it.
#: Was a local inside validate() until 2026-07-26 (ISS-0012); a local is a
#: constant no table can register and no check can reach.
DESCOPED_STATUSES = ("deferred", "cancelled", "superseded")

#: Statuses that resolve an item's place in a parent's scope / a requirement's
#: delivery. Applied to a feature's tasks (VERIFY) and to a requirement's
#: implementing features (REQ-STALE), so it must be legal for both types.
#: `deferred` is deliberately absent (STATUSES.md, "Deferral and re-adoption").
RESOLVED_STATUSES = ("done", "cancelled", "superseded")

#: Feature statuses meaning "already being implemented" (REQ-PREMATURE).
#:
#: Was an inline ("in-progress", "in-review", "done") literal until 2026-07-26 --
#: two thirds retired vocabulary after ADR-0012, so the warning could only ever
#: fire on `done` and never on a feature actually mid-build, which is the case it
#: exists to catch. The second instance of the miss recorded in ISS-0011.
FEATURE_ACTIVE_STATUSES = ("doing", "review", "done")

#: Feature status -> the plan statuses that track it (PLAN-FOLLOWS). Keys are
#: feature statuses, values are plan statuses.
#:
#: `deferred` and `cancelled` are deliberately absent: a parked feature's plan may
#: honestly stay `draft` or become `superseded`, and guessing between them would
#: produce noise rather than signal.
#:
#: Keyed on `in-progress`/`in-review` until 2026-07-26, which meant `.get()`
#: returned None for every actively-built feature and the check silently never
#: fired -- the third instance of the ISS-0011 miss, and the one with the widest
#: reach, since PLAN-FOLLOWS exists precisely to track a plan through the build.
PLAN_FOLLOWS_FEATURE = {
    "backlog": {"draft"},
    "planned": {"draft"},
    "doing": {"active"},
    "review": {"active"},
    "done": {"done"},
    "superseded": {"superseded"},
}

#: Snapshot collection -> the statuses at which a REVIEW verdict is required
#: (QUALITY.md "Independent review"). Inline as
#: `(("tests", {"passing"}), ("changes", {"merged"}))` until ISS-0014 -- the
#: last inline status collection in the file, and the one that falsified
#: ISS-0013's "no inline status literal remains" claim.
#: **`changes` left this table on 2026-08-12 (upstream ADR-0019).** Synced
#: from the canonical script rather than edited here: `tools/scripts/` is
#: template-owned, and the decision it implements lives in project-os-dev.
#: The registry stopped counting the obligation a day earlier (ADR-0023),
#: and the surface and the validator disagreed until this landed.
REVIEW_SETTLED_STATUSES = {
    "tests": ("passing",),
}

#: Verdicts that leave work owed -- a reviewer asked for something (ISS-0253).
#: Mirrors `cockpit.OWED_VERDICTS`; the two are pinned by
#: `test_the_validator_and_the_cockpit_agree_on_which_verdicts_owe`.
OWED_VERDICTS = frozenset({"changes-requested", "rejected"})

#: Statuses at which the work a verdict judged is FINISHED, across every note
#: type (ISS-0253). Cross-type by construction -- the population it describes
#: is 30 `done`, 8 `merged`, 4 `implemented` and 9 `fixed` -- so it cannot be
#: registered in FLAT_STATUS_TABLES, which pairs one collection with one type.
#:
#: *(This comment said 27/7/4/5 for one commit, restating the figures ISS-0253
#: filed and this file's own PROMOTIONS entry now calls a coincidence of two
#: errors. Corrected against `git archive f5ca55b` -- and it is the third
#: place the same unmeasured number had been copied to.)*
#: `validate_status_tables` therefore asserts each value is legal for at least
#: one type instead, which is the cross-type form of the same ISS-0011 guard.
REVIEW_TERMINAL_STATUSES = frozenset({
    "done", "fixed", "implemented", "merged", "closed", "cancelled",
    "superseded", "retired", "released", "accepted", "declined", "passing",
})

#: Statuses at which an acceptance test never sits, and therefore the exact
#: gates ADR-0031 relies on staying off. `passing` is the review gate and the
#: runner-only rule; `ready` is the obligation registry's `Run`. A note at
#: `level: acceptance` holding either of these means the merge's central
#: construction has failed -- and it fails silently, as several hundred rows
#: arriving on a badge nobody can act on (ADR-0027). ACCEPTANCE-STATUS is an
#: ERROR rather than a warning for that reason.
ACCEPTANCE_FORBIDDEN_STATUSES = ("ready", "passing", "failing")


#: A manual test's marks that count as settled -- the same three
#: `acceptance.Item.settled` reads, named here because the validator does not
#: import the cockpit package.
_SETTLED_MARKS = ("done", "incomplete", "canceled", "x", "X", "/", "~", "-")
#: The word half of the above — safe to strip and lowercase, unlike the
#: characters, where surrounding space is a typo rather than formatting.
_SETTLED_WORDS = ("done", "incomplete", "canceled")


#: The ledger outcomes that clear a check, and those that survive a sealed
#: ledger. Restated from release-test.py (CLEARING, PERSISTS), whose `resolve()`
#: these rules follow; TAXONOMY.md "Acceptance outcomes" is the source.
_LEDGER_CLEARING = frozenset({"pass", "partial", "na", "excused"})
_LEDGER_PERSISTS = frozenset({"pass", "partial", "na"})


def _ledger_cleared(root):
    """Checks a repo's acceptance ledgers currently clear, or None without ledgers.

    project-os-dev ISS-0060: VERIFY-ACCEPTANCE read only a note's `mark:`, while
    LEDGER-FIELD refuses `mark:` on a note in a repo that keeps ledgers, so in
    such a repo the warning could never be cleared. Where ledgers exist, a check
    is settled by them instead. Resolution follows release-test.py's `resolve()`:
    per platform, oldest sealed ledger first and the open one last; a later
    verdict supersedes an earlier one; an invalidation clears the standing
    verdict; only `pass`, `partial` and `na` survive a sealed ledger. A check is
    settled when it is cleared on at least one platform.
    """
    import json
    d = root / "docs" / LEDGERS_REL
    if not d.is_dir():
        return None
    files = sorted(d.glob("*.json"))
    if not files:
        return None
    by_platform = {}
    for path in files:
        m = LEDGER_NAME_RE.match(path.stem)
        if not m:
            continue                 # LEDGER-NAME reports it
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue                 # LEDGER-PARSE reports it
        if not isinstance(raw, dict):
            continue
        sealed = str(raw.get("sealed") or "").strip()
        by_platform.setdefault(m.group(1), []).append((bool(sealed), sealed, raw.get("entries") or []))
    cleared = set()
    for ledgers in by_platform.values():
        ledgers.sort(key=lambda l: (not l[0], l[1]))
        standing, transient = {}, {}
        for is_sealed, _, entries in ledgers:
            rows = [e for e in entries if isinstance(e, dict)]
            for e in sorted(rows, key=lambda e: str(e.get("date") or "")):
                check = str(e.get("check") or "").strip()
                mark = _entry_result(e)
                if str(e.get("invalidated_by") or "").strip():
                    standing.pop(check, None)
                    transient.pop(check, None)
                elif mark in _LEDGER_PERSISTS:
                    standing[check] = mark
                    transient.pop(check, None)
                elif not is_sealed:
                    transient[check] = mark
        for check, mark in {**standing, **transient}.items():
            if mark in _LEDGER_CLEARING:
                cleared.add(check)
    return cleared


def _test_commands(fm):
    """The commands that test a note: its `command:`, or each platform's in `commands:`.

    `commands.<platform>` is a command CI runs on that platform
    (project-os-dev ISS-0108), and `release-test.py` counts the check as
    automated there. The gate has to agree, or a check CI runs on Android is
    reported unsettled although no sheet will ever owe it (ISS-0111). An empty
    value is skipped: CHECK-COMMANDS already reports it.
    """
    command = str(fm.get("command", "") or "").strip()
    if command:
        return [command]
    commands = fm.get("commands")
    if not isinstance(commands, dict):
        return []
    return [v.strip() for _, v in sorted(commands.items(), key=lambda kv: str(kv[0]))
            if isinstance(v, str) and v.strip()]


def _acceptance_is_settled(note_id, note_index, ledger_cleared=None):
    """Whether a manual test's verdict settles it (ADR-0034).

    The manual half of one rule: an executable test is settled when the runner
    says `passing`; a manual one is settled when its `mark:` says so. Both
    characters and words are read, because a repo that has not migrated its
    vocabulary must keep gating correctly.
    """
    entry = note_index.get(note_id)
    if not entry:
        return False
    fm = entry[1] or {}
    if str(fm.get("command", "") or "").strip():
        return str(fm.get("status", "") or "").strip() == "passing"
    if ledger_cleared is not None:
        return note_id in ledger_cleared
    # **Never strip the character form.** `" x"` and `"x "` are the exact typos
    # the row parser refuses to normalise, and stripping moved them from
    # unrecognised-and-blocking to settled. `acceptance.normalise_mark` was
    # fixed for this on 2026-08-18 and **this copy was not** — which is the copy
    # that gates pre-commit and CI, so the fix landed everywhere except where it
    # mattered most. Found by the second independent review.
    raw = str(fm.get("mark", "") or "")
    mark = raw.strip('"')
    if mark not in _SETTLED_MARKS:
        # A WORD may carry surrounding space (YAML scalars do); a CHARACTER may
        # not, because a space beside it is a typo and not formatting.
        word = mark.strip().lower()
        mark = word if word in _SETTLED_WORDS else mark
    return mark in _SETTLED_MARKS


def _release_version_key(raw):
    """`2.1.10` -> `(2, 1, 10)`, so `2.1.10` sorts above `2.1.9`.

    A compact restatement of `publication._version_key`. This module is
    stdlib-only and copied whole into every downstream repo, so it cannot
    import the package -- the same deliberate duplication `_acceptance_is_settled`
    and the command-target parser carry, and `tests/test_release_preparing.py`
    holds the two to the same answers.
    """
    parts = []
    for chunk in re.split(r"[.\-+]", str(raw or "").strip().lstrip("vV")):
        if chunk.isdigit():
            parts.append(int(chunk))
        elif chunk:
            break
    return tuple(parts)


def _preparing_conflicts(note_index):
    """Platforms carrying **more than one** release in preparation ([[TASK-0557]]).

    Decided: one release at a time is prepared per platform; releases for
    different platforms may be under way at once.

    **Two on one platform is the state [[ADR-0037]]'s ledger cannot
    represent**: one working ledger per platform, and sealing assigns it to a
    release, so a verdict recorded while two were open would belong to neither
    by construction. That is why it is an ERROR and not a warning.

    *Preparing* is narrower than `draft`: a draft a shipped version has already
    overtaken is stale record-keeping, not a release in preparation.
    `your-trainer` carries `REL-0008` at `draft`, version 2.0.2, with 2.1.6
    shipped -- counting it would report a conflict that is not one.
    """
    releases = []
    for note_id, entry in (note_index or {}).items():
        fm = (entry[1] if entry else None) or {}
        if note_type(fm) != "release":
            continue
        releases.append((
            note_id,
            str(fm.get("status", "") or "").strip().lower(),
            _release_version_key(fm.get("version")),
            str(fm.get("platform", "") or "").strip().lower(),
            #: **`preparing:` is FRONTMATTER, not a status** (FEAT-0105).
            #: `publication.preparing` reads this field, and the first cut of
            #: this rule keyed on `status: draft` alone -- so the validator and
            #: the library would have disagreed about what *preparing* means,
            #: which is [[REQ-0059]]'s forbidden shape and the third instance
            #: found in this phase. Two open drafts nobody has declared for
            #: ship are a normal repo, not an error.
            str(fm.get("preparing", "") or "").strip().lower()
            in ("true", "yes", "1"),
        ))
    shipped = max((v for _i, st, v, _p, _q in releases if st == "released"),
                  default=())
    by_platform = {}
    for note_id, status, version, platform, is_preparing in sorted(releases):
        if is_preparing and status == "draft" and version > shipped:
            by_platform.setdefault(platform, []).append(note_id)
    return {p: ids for p, ids in by_platform.items() if len(ids) > 1}


def _is_acceptance_test(note_id, note_index):
    """True when `note_id` names a test at `level: acceptance`."""
    entry = note_index.get(note_id)
    if not entry:
        return False
    fm = entry[1] or {}
    return str(fm.get("level", "") or "").strip().lower() == "acceptance"


#: **Does the thing a `command:` names still exist?** (ADR-0039)
#:
#: A deliberate duplicate of `command_targets.py`. This module is stdlib-only
#: and self-contained because it is copied whole into every downstream repo, so
#: it cannot import the package. `tests/test_command_target_parity.py` asserts
#: the two agree on every command in the corpus and on the constructed cases --
#: the same treatment `_SETTLED_MARKS` gets, for the same reason.
#:
#: Three answers, never two. A command naming no target this can find is
#: UNCHECKABLE, not resolved and not broken: 5 of the fleet's 139 automated
#: notes are that shape, and calling them either would be a lie in one
#: direction or the other.
#: TAXONOMY.md, `needs` (tests); the same tuple as run-tests.py's NEEDS.
TEST_NEEDS = ("network", "simulator", "emulator", "device", "hardware")

CMD_RESOLVES, CMD_BROKEN, CMD_UNCHECKABLE = "resolves", "broken", "uncheckable"
_CMD_JVM_CLASS = re.compile(r"(?:--tests|class=)\s*([A-Za-z_][\w.]*\.[A-Z]\w+)")
_CMD_JVM_SUFFIXES = (".kt", ".java")
_CMD_SOURCE_PATH = re.compile(r"\.(py|ts|tsx|js|mjs|swift)$")


def command_targets(command):
    """Every target a command names, as (kind, value). Mirrors `command_targets.targets`."""
    out = []
    if not command:
        return out
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError:
        tokens = []
    for token in tokens:
        if token.startswith("-"):
            continue
        head = token.split("::", 1)[0]
        if _CMD_SOURCE_PATH.search(head):
            out.append(("path", head))
    for match in _CMD_JVM_CLASS.finditer(command):
        out.append(("class", match.group(1)))
    return out


#: Folders a test's source never lives in. Searching them made the validator
#: take 197 s instead of 9 s on your-health, whose tree holds 23,000 files,
#: most of them build output and a Python environment (project-os-dev
#: ISS-0068). The cockpit's `command_targets.py` skips the same folders.
_CMD_SKIP_DIRS = frozenset({".git", "build", "node_modules", ".venv", "venv",
                            ".gradle", "__pycache__", ".pytest_cache", "dist",
                            "DerivedData", "Pods", ".idea"})
_CMD_FILE_NAMES = {}


def _command_file_names(root):
    """Every file name under `root`, outside _CMD_SKIP_DIRS, listed once per run."""
    key = str(root)
    if key not in _CMD_FILE_NAMES:
        import os
        names = set()
        for _dir, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in _CMD_SKIP_DIRS]
            names.update(files)
        _CMD_FILE_NAMES[key] = names
    return _CMD_FILE_NAMES[key]


def _command_target_exists(kind, value, root):
    if kind == "path":
        if (root / value).exists():
            return True
        return Path(value).name in _command_file_names(root)
    leaf = value.rsplit(".", 1)[-1]
    return any(leaf + suffix in _command_file_names(root) for suffix in _CMD_JVM_SUFFIXES)


def _command_target_checkable(kind, value, root):
    """Is there source here to look in at all?

    A missing file inside a directory that exists is a RENAME. A missing
    directory is a tree that was never here. Without this the validator
    silently depends on the source tree: against a docs-only checkout every
    automated test reports a broken command at once -- 71 errors over a valid
    corpus, which is how a gate teaches people to stop reading it.
    """
    if kind == "path":
        return (root / value).parent.is_dir()
    return any(name.endswith(_CMD_JVM_SUFFIXES) for name in _command_file_names(root))


def resolve_command(command, root):
    """CMD_RESOLVES / CMD_BROKEN / CMD_UNCHECKABLE. Mirrors `command_targets.resolve`."""
    found = command_targets(command)
    if not found:
        return CMD_UNCHECKABLE
    checkable = [(k, v) for k, v in found if _command_target_checkable(k, v, root)]
    if not checkable:
        return CMD_UNCHECKABLE
    for kind, value in checkable:
        if not _command_target_exists(kind, value, root):
            return CMD_BROKEN
    return CMD_RESOLVES


def _repo_has_an_acceptance_suite(note_index):
    """Does this repo hold any acceptance check at all? ([[TASK-0523]])

    The uncovered-feature rule is meaningless where there is nothing to cover
    WITH. Measured across the twelve `SNAPSHOT.yaml`-bearing repos 2026-08-20:
    **225** terminal features have no acceptance check under this rule, and
    **only three repos hold a suite** -- so **86** of them sit in repos with
    nothing to cover WITH, and firing there would scold them for not using a
    mechanism they have never adopted. (86 is the stable figure: the fleet and
    suite totals move under every commit, the nine no-suite repos do not.)
    """
    for _id, entry in (note_index or {}).items():
        fm = (entry[1] if entry else None) or {}
        if str(fm.get("level", "") or "").strip().lower() == "acceptance":
            return True
    return False


def _features_covered_by_acceptance(note_index):
    """Every `FEAT-*` named in the `covers:` of an acceptance check.

    The reverse index, the direction [[ADR-0032]] settled on: the test names
    what it covers, and nothing maintains a second copy on the feature.

    **`level: acceptance` only, and that filter is load-bearing.** Dropping it
    -- counting any note's `covers:` as coverage -- silences roughly a third of
    the rule's findings by letting a unit test stand in for an acceptance
    check, which is the reports-silence failure this rule exists to remove.
    """
    covered = set()
    for _id, entry in (note_index or {}).items():
        fm = (entry[1] if entry else None) or {}
        if str(fm.get("level", "") or "").strip().lower() != "acceptance":
            continue
        for ref in (fm.get("covers") or []):
            for match in re.finditer(r"FEAT-\d+", str(ref)):
                covered.add(match.group(0))
    return covered


#: Test statuses that only the runner may write (TEST-FIELDS, ADR-0010).
#: Inline until ISS-0013 -- the second round of review found it, which is the
#: point: an inline literal is invisible to the guard by construction.
TEST_RUNNER_STATUSES = ("passing", "failing")

#: Requirement statuses meaning "not yet advanced to terminal" (REQ-STALE).
#: Inline until ISS-0013, same reason.
REQ_UNADVANCED_STATUSES = ("draft", "approved")

#: Prefix -> note type, for the metric filters below. Separate from
#: COLLECTION_TYPE, which is keyed by snapshot collection rather than ID prefix.
METRIC_PREFIX_TYPE = {
    "FEAT": "feature", "TASK": "task", "ISS": "issue", "PHASE": "phase",
    "TST": "test", "RISK": "risk", "REQ": "requirement", "REL": "release",
    # `ADR` was absent until ISS-0016 and nothing noticed, because
    # `decisions_total` is a total (`allowed is None`) and the check `continue`d
    # before reaching the prefix. Every total metric was unguarded the same way.
    "ADR": "adr",
    # `CHK` is retired (ADR-0031): acceptance checks are tests and their ids
    # live in the `TST` space. The prefix stays in ID_PREFIXES so that a
    # `[[CHK-0001]]` alias in an older note still resolves.
}

#: metric name -> (ID prefix, statuses counted). `None` means "count them all".
#:
#: These were nine inline set literals inside compute_metric_counts, one of which
#: (risks_open, then {"open", "mitigating", "monitoring"}) carried two retired
#: values and had been counting one status while reading as though it counted
#: three. ISS-0012 hoisted that one; ISS-0013's review pointed out its eight
#: siblings were still inline, which is the same bug waiting for the next rename.
#: As a table they are checked like everything else.
METRIC_STATUS_FILTERS = {
    "features_total": ("FEAT", None),
    "features_done": ("FEAT", ("done",)),
    "phases_total": ("PHASE", None),
    "phases_done": ("PHASE", ("done",)),
    "tasks_total": ("TASK", None),
    "tasks_done": ("TASK", ("done",)),
    "tasks_deferred": ("TASK", ("deferred",)),
    "tests_total": ("TST", None),
    "tests_passing": ("TST", ("passing",)),
    "tests_failing": ("TST", ("failing",)),
    "issues_open": ("ISS", ("open",)),
    "issues_triage": ("ISS", ("triage",)),
    "issues_deferred": ("ISS", ("deferred",)),
    "requirements_total": ("REQ", None),
    "requirements_implemented": ("REQ", ("implemented",)),
    "risks_open": ("RISK", ("open",)),
    "releases_total": ("REL", None),
    "decisions_total": ("ADR", None),
}

#: Snapshot collection -> the terminal status for that type. Keyed by collection
#: name because that is how the snapshot names them; TERMINAL_TYPES maps each key
#: to the note type its value must be legal for.
TERMINAL = {
    "tasks": "done",
    "issues": "fixed",   # ADR-0008: `closed` merged into `fixed`; 3% follow-through fleet-wide
    "requirements": "implemented",
    "features": "done",
}
TERMINAL_TYPES = {
    "tasks": "task",
    "issues": "issue",
    "requirements": "requirement",
    "features": "feature",
}

#: Flat status collections, with the note types each is compared against.
#: validate_status_tables walks this, so adding a status table means adding a row
#: here rather than remembering to write another check by hand.
#: The issue statuses ISSUE-REPORTER and ISSUE-QUESTION check (ADR-0047).
#: `deferred` is parked work, not an open question, so it is left out.
OPEN_ISSUE_STATUSES = {"triage", "open"}

FLAT_STATUS_TABLES = {
    # Registered rather than exempted: every value in it IS a test status, and
    # the point of the collection is that an acceptance test must not hold one.
    # A typo here would silently disarm ADR-0031's central construction.
    "ACCEPTANCE_FORBIDDEN_STATUSES": (ACCEPTANCE_FORBIDDEN_STATUSES, ("test",)),
    "RESOLVED_STATUSES": (RESOLVED_STATUSES, ("task", "feature")),
    "FEATURE_ACTIVE_STATUSES": (FEATURE_ACTIVE_STATUSES, ("feature",)),
    "CLOSED_PHASE_STATUSES": (CLOSED_PHASE_STATUSES, ("phase",)),
    "DESCOPED_STATUSES": (DESCOPED_STATUSES, ("requirement",)),
    "TEST_RUNNER_STATUSES": (TEST_RUNNER_STATUSES, ("test",)),
    "REQ_UNADVANCED_STATUSES": (REQ_UNADVANCED_STATUSES, ("requirement",)),
    "OPEN_ISSUE_STATUSES": (OPEN_ISSUE_STATUSES, ("issue",)),
}


#: Tables checked explicitly above rather than through FLAT_STATUS_TABLES.
#: Named, not identified: see the completeness assertion for why id() is unsafe.
_CHECKED_TABLE_NAMES = frozenset({
    "ALLOWED_STATUS", "PHASE_RESOLVED", "PLAN_FOLLOWS_FEATURE", "TERMINAL",
    "TERMINAL_TYPES", "METRIC_STATUS_FILTERS", "METRIC_PREFIX_TYPE",
    "COLLECTION_TYPE", "REVIEW_SETTLED_STATUSES", "FLAT_STATUS_TABLES",
    "PROMOTIONS", "METRIC_PREFIXES", "REVIEW_TERMINAL_STATUSES",
})

#: Module-level string collections that are deliberately NOT status collections.
#: The completeness assertion walks every tuple/list/set/frozenset of strings at
#: module scope and demands each be either registered or named here, so this is a
#: record of decisions rather than a suppression.
#:
#: It checked only `tuple`, and only names passing `.isupper()`, until ISS-0013 --
#: a module-level `set` of statuses evaded it entirely, which made the guard's
#: own coverage claim false in the same way ISS-0012 did. Type and case are not
#: what makes something a status table.
_NON_STATUS_COLLECTIONS = frozenset({
    "STRUCTURAL_CODES",     # the checks that still judge an archived note (ISS-0091)
    "RULE_ARRIVED",         # the day each content rule arrived (ISS-0094)
    "TOOL_WRITTEN_FIELDS",  # frontmatter fields the tools write into old notes (ISS-0097)
    "_OPTIONAL_CITATIONS",  # files a citation may name before a repo has them (ISS-0052)
    "INDEX_COVERAGE",       # index files and the directories they list (ISS-0052)
    "TEST_NEEDS",           # what a test's command needs beyond the commit (project-os-dev TASK-0218)
    # ADR-0037: the acceptance LEDGER's outcome vocabulary, its reason-bearing
    # subset, and how a result arrived. None is a status, and registering them
    # as one would assert the opposite of what they exist to preserve: a
    # verdict is an EVENT, deliberately outside the status vocabulary, which is
    # what keeps 671 acceptance tests off the review gate and off a badge.
    # Caught by this guard on the day they were added — the fourth time it has
    # earned its keep.
    # ADR-0039: SOURCE FILE SUFFIXES a JVM test class could live in. Not a
    # status by any reading, and caught by this guard the moment the resolver
    # landed -- the fifth time it has earned its keep, and the second time in
    # one day that a collection added for a good reason was stopped from
    # entering the status vocabulary by accident.
    "_CMD_JVM_SUFFIXES",
    "_CMD_SKIP_DIRS",        # folder names the command search skips
    "LEDGER_MARKS",
    "LEDGER_NEEDS_REASON",
    "LEDGER_METHODS",
    "LEDGER_MOVED_FIELDS",
    "RELEASE_TEST_OLD_OWN",       # renamed paths (project-os-dev ADR-0050)
    "RELEASE_TEST_OLD_TEMPLATE",
    "_LEDGER_CLEARING",      # ledger outcomes, restated from release-test.py
    "_LEDGER_PERSISTS",
    "ID_PREFIXES",           # note ID prefixes
    "RELATIONSHIP_FIELDS",   # frontmatter field names
    # The registry's own bookkeeping. Named rather than exempted by identity:
    # after ISS-0016 the walk is name-keyed, and an identity exemption is
    # exactly the mechanism that made an unregistered table invisible.
    "_CHECKED_TABLE_NAMES",
    "_NON_STATUS_COLLECTIONS",
    # Python's builtins, which is a dict, not a module, when this file is
    # imported rather than run. grandfather.py --old imports it to record a
    # rule's old findings (project-os-dev TASK-0234).
    "__builtins__",
    # ISS-0124 / ISS-0163: note TYPES and frontmatter KEYS, not statuses.
    # Both were caught by this very guard on the day they were added, which is
    # the behaviour ISS-0012 and ISS-0013 paid for.
    "STATUS_FREE_TYPES",
    # ADR-0034: acceptance VERDICTS, not statuses. A manual test's verdict lives
    # in `mark:` precisely so it is not a status -- which is the construction
    # that keeps a suite of several hundred out of the review gate and off a
    # badge -- so registering these as statuses would assert the opposite of the
    # thing they exist to preserve. Caught by this guard on the day it was
    # added, which is the third time it has earned its keep.
    "_SETTLED_MARKS",
    "_SETTLED_WORDS",
    "MANUAL_DECLARATION_KEYS",
    # File suffixes a design may show (DESIGN-ASSET, 2026-09-12). Caught by
    # this guard on the day it was added, like the four above it.
    # ISS-0253: review VERDICTS, not statuses. `changes-requested` is not a
    # status of anything and never was -- registering it as one would fail
    # STATUS-TABLE against every type in ALLOWED_STATUS.
    "OWED_VERDICTS",
    "DESIGN_IMAGE_SUFFIXES",
})


def _check_values(report, label, values, note_type):
    """One STATUS-TABLE assertion: every value legal for note_type."""
    allowed = ALLOWED_STATUS.get(note_type)
    if allowed is None:
        report.error("STATUS-TABLE", "%s is compared against note type '%s', which has no entry in ALLOWED_STATUS; one table knows a type the other does not" % (label, note_type))
        return
    unknown = sorted(set(values) - allowed)
    if unknown:
        phrasing = ("is not an allowed %s status" % note_type if len(unknown) == 1
                    else "are not allowed %s statuses" % note_type)
        report.error("STATUS-TABLE", "%s contains %s, which %s in ALLOWED_STATUS (%s); a value was renamed in one status table and not the other -- see ISS-0011" % (
            label,
            ", ".join("'%s'" % u for u in unknown),
            phrasing,
            ", ".join(sorted(allowed))))


def validate_status_tables(report):
    """STATUS-TABLE -- every value in PHASE_RESOLVED must be a real status.

    The regression guard for ISS-0011. Two independent status tables ship in
    this file, and a value renamed in one but not the other fails silently in
    the worst possible way: the gate does not error, it simply stops recognising
    the renamed status, and every repo keeps passing. A 41-value vocabulary
    migration (ADR-0012) shipped green over exactly that.

    Checked against the ALLOWED_STATUS *constant*, not `load_allowed_status`'s
    per-repo STATUSES.md overlay. Both tables ship here, so their agreement is an
    internal invariant of the validator -- a downstream repo customising its own
    taxonomy must not be able to turn this red, and equally must not be able to
    hide a genuine mismatch by widening its own allowed set.

    Deliberately one-directional: every value in a table must be a real status,
    but a status need not appear in any table. `deferred`, `open` and `triage`
    are all legal and all correctly absent from PHASE_RESOLVED.

    Covers every status collection at MODULE SCOPE. That qualifier is load-bearing
    and was absent twice; see below.

      PHASE_RESOLVED         per-type -- each key's values checked against that type
      FLAT_STATUS_TABLES     flat collections, each with the types it applies to
      PLAN_FOLLOWS_FEATURE   a mapping BETWEEN two vocabularies: feature statuses
                             as keys, plan statuses as values, both checked
      TERMINAL               collection -> terminal status, via TERMINAL_TYPES
      METRIC_STATUS_FILTERS  metric -> (prefix, statuses), via METRIC_PREFIX_TYPE
      REVIEW_SETTLED_STATUSES  collection -> statuses, via COLLECTION_TYPE
      (type tables)          COLLECTION_TYPE / TERMINAL_TYPES / METRIC_PREFIX_TYPE
                             hold note TYPES, asserted to exist in ALLOWED_STATUS
      (completeness)         every module-level tuple/list/set/frozenset/dict
                             holding a string, at any nesting depth, is either
                             registered above or named in _NON_STATUS_COLLECTIONS

    All three of the misses ISS-0011 records would have failed here.

    ISS-0012 records the sequel, and it is the more instructive one. The first
    version of this function walked FLAT_STATUS_TABLES, and CLOSED_PHASE_STATUSES
    was hoisted to module scope by the very commit that added the guard -- and
    then not registered in it. Renaming `done` there and nowhere else left
    --self-check green while PHASE-CHILDREN silently stopped firing: the exact
    failure this function claims to make impossible, reintroduced by the fix for
    it, and found only by an independent reviewer who tried to break it rather
    than reading the docstring. Registration is manual, so it can be forgotten;
    the completeness assertion below is what makes forgetting loud.
    """
    for note_type, resolved in sorted(PHASE_RESOLVED.items()):
        _check_values(report, "PHASE_RESOLVED['%s']" % note_type, resolved, note_type)

    for name, (values, note_types) in sorted(FLAT_STATUS_TABLES.items()):
        for note_type in note_types:
            _check_values(report, "%s (applied to %s notes)" % (name, note_type), values, note_type)

    _check_values(report, "PLAN_FOLLOWS_FEATURE keys", PLAN_FOLLOWS_FEATURE.keys(), "feature")
    plan_values = set()
    for expected in PLAN_FOLLOWS_FEATURE.values():
        plan_values.update(expected)
    _check_values(report, "PLAN_FOLLOWS_FEATURE values", plan_values, "plan")

    #: **Cross-type, so `_check_values` cannot be used** (ISS-0253).
    #: REVIEW_TERMINAL_STATUSES spans every note type, and asserting it
    #: against any single one would report `merged` as an illegal task status.
    #: The equivalent assertion is that each value is a real status SOMEWHERE
    #: -- which is what catches the ISS-0011 rename this guard exists for.
    _every_status = set()
    for _allowed in ALLOWED_STATUS.values():
        _every_status.update(_allowed)
    _unknown = sorted(REVIEW_TERMINAL_STATUSES - _every_status)
    if _unknown:
        report.error("STATUS-TABLE", "REVIEW_TERMINAL_STATUSES contains %s, which no type in ALLOWED_STATUS holds; a value was renamed in one status table and not the other -- see ISS-0011" % ", ".join("'%s'" % u for u in _unknown))
    for collection, settled in sorted(REVIEW_SETTLED_STATUSES.items()):
        note_types = COLLECTION_TYPE.get(collection)
        if not note_types:
            report.error("STATUS-TABLE", "REVIEW_SETTLED_STATUSES names collection '%s', which has no entry in COLLECTION_TYPE" % collection)
            continue
        for note_type in sorted(note_types):
            _check_values(report, "REVIEW_SETTLED_STATUSES['%s']" % collection, settled, note_type)

    # METRIC_PREFIXES decides which IDs are counted at all. It was exempted by
    # name and checked against nothing, so renaming a prefix there left every
    # metric using it permanently reading 0 -- with the METRICS check agreeing,
    # because it compares the snapshot against the same broken computation
    # (ISS-0016).
    declared = {prefix for prefix, _ in METRIC_STATUS_FILTERS.values()}
    missing = sorted(declared - set(METRIC_PREFIXES))
    if missing:
        report.error("STATUS-TABLE", "METRIC_STATUS_FILTERS counts prefix(es) %s that METRIC_PREFIXES does not collect, so those metrics silently read 0" % ", ".join("'%s'" % m for m in missing))
    unused = sorted(set(METRIC_PREFIXES) - declared)
    if unused:
        report.error("STATUS-TABLE", "METRIC_PREFIXES collects prefix(es) %s that no metric uses; one table knows an ID prefix the other does not" % ", ".join("'%s'" % u for u in unused))

    for metric, (prefix, allowed) in sorted(METRIC_STATUS_FILTERS.items()):
        # The prefix is checked for EVERY metric, including totals. Skipping
        # totals was ISS-0016: a mistyped prefix makes `by_prefix.get(prefix,
        # [])` return [], so the metric silently reads 0 rather than erroring --
        # and "no decisions recorded" is a plausible-looking number, which is
        # what makes it worse than a crash. Seven of the eighteen metrics are
        # totals and all seven were unguarded.
        note_type = METRIC_PREFIX_TYPE.get(prefix)
        if note_type is None:
            report.error("STATUS-TABLE", "METRIC_STATUS_FILTERS['%s'] counts prefix '%s', which has no entry in METRIC_PREFIX_TYPE; a mistyped prefix silently counts zero rather than failing" % (metric, prefix))
            continue
        if allowed is None:
            continue   # a total: the prefix is the whole contract
        _check_values(report, "METRIC_STATUS_FILTERS['%s']" % metric, allowed, note_type)

    for collection, status in sorted(TERMINAL.items()):
        note_type = TERMINAL_TYPES.get(collection)
        if note_type is None:
            report.error("STATUS-TABLE", "TERMINAL names collection '%s', which has no entry in TERMINAL_TYPES, so its terminal status is checked against nothing" % collection)
            continue
        _check_values(report, "TERMINAL['%s']" % collection, (status,), note_type)

    # The type side of the same problem. These tables hold note TYPES rather than
    # statuses, so _check_values does not apply -- but a type renamed here and not
    # in ALLOWED_STATUS fails exactly as quietly, and the completeness walk below
    # cannot tell a table of types from a table of statuses. Assert them.
    # `decision` is an alias of `adr` (COLLECTION_TYPE maps decisions to both).
    # ISS-0015 made STATUS-VALUE check the UNION of a collection's types, which
    # is correct -- and which means a value legal for only one of the pair
    # becomes legal for both. Nothing asserted the rows stay equal, so widening
    # `decision` silently widened `adr` too (ISS-0016).
    for a, b in (("adr", "decision"),):
        if ALLOWED_STATUS.get(a) != ALLOWED_STATUS.get(b):
            report.error("STATUS-TABLE", "ALLOWED_STATUS['%s'] and ALLOWED_STATUS['%s'] are aliases but differ (%s); STATUS-VALUE checks their union, so a value legal for one becomes legal for both" % (
                a, b, " vs ".join(", ".join(sorted(ALLOWED_STATUS.get(k) or ())) for k in (a, b))))

    for label, types in (("COLLECTION_TYPE", {t for ts in COLLECTION_TYPE.values() for t in ts}),
                         ("TERMINAL_TYPES", set(TERMINAL_TYPES.values())),
                         ("METRIC_PREFIX_TYPE", set(METRIC_PREFIX_TYPE.values()))):
        unknown = sorted(types - set(ALLOWED_STATUS))
        if unknown:
            report.error("STATUS-TABLE", "%s names note type(s) %s with no entry in ALLOWED_STATUS; a type renamed in one table and not the other leaves the check comparing against nothing" % (
                label, ", ".join("'%s'" % u for u in unknown)))

    # Completeness. Registration is a manual step, and ISS-0012 is what a missed
    # one costs: a table guarded by nothing reads exactly like a table guarded by
    # this function. So assert the registry covers every module-level string
    # collection rather than trusting the author to remember -- a new constant is
    # loud on its first run, not at the next rename.
    #
    # Shape-agnostic, and it took three rounds of review to get there. It saw only
    # `tuple` until ISS-0013 (a module-level `set` evaded it) and only non-dict
    # containers until ISS-0014 -- while PHASE_RESOLVED, the file's most-used
    # table, is a dict. Anything holding strings, nested to any depth, counts.
    # Keyed on NAME, not id(). Identity looked natural and was wrong: CPython
    # deduplicates equal tuple constants in a code object, so two module-level
    # tables with the same literal are the SAME OBJECT. Status tables routinely
    # share values -- ("done", "superseded") appears in several -- so a new
    # unregistered table would silently inherit a registered one's identity and
    # pass. Demonstrated in ISS-0016: adding ISSUE_ARCHIVED_STATUSES =
    # ("done", "superseded") and RISK_STALE_STATUSES = ("draft", "approved"),
    # both illegal for the types they name and registered nowhere, left
    # --self-check green. A name cannot be interned into another name.
    registered = set(FLAT_STATUS_TABLES)
    registered.update(_CHECKED_TABLE_NAMES)

    def _holds_strings(value, seen=None):
        """True if value is a container with a string anywhere inside it.

        Unbounded, and cycle-safe by identity rather than by a depth cap. It
        capped at depth 4 until ISS-0015 -- which is a defensible implementation
        and an indefensible pair with a docstring promising "any nesting depth".
        Given the choice between weakening the sentence and making it true, make
        it true: a cap is an arbitrary number a future table can exceed, and the
        only reason for one was cycles, which `seen` handles properly.
        """
        if isinstance(value, str):
            return True
        if not isinstance(value, (tuple, list, set, frozenset, dict)):
            return False
        seen = set() if seen is None else seen
        if id(value) in seen:
            return False
        seen.add(id(value))
        items = ([x for kv in value.items() for x in kv] if isinstance(value, dict)
                 else list(value))
        return any(_holds_strings(v, seen) for v in items)

    for name, value in sorted(globals().items()):
        # Only the allow-list itself is exempt by identity. Skipping names by
        # shape -- a leading underscore, a lowercase letter -- is how a status
        # collection hides, which is the whole lesson of ISS-0013.
        if name in _NON_STATUS_COLLECTIONS or name in registered:
            continue
        if isinstance(value, str) or not isinstance(value, (tuple, list, set, frozenset, dict)):
            continue
        if not _holds_strings(value):
            continue
        report.error("STATUS-TABLE", "%s is a module-level collection holding strings that no status table registers; if any of them are statuses, register it, and if none are, name it in _NON_STATUS_COLLECTIONS -- an unregistered status collection is what ISS-0012 and ISS-0013 both were" % name)


def is_sentinel_id(digits):
    """True for all-9s sentinel IDs (PHASE-999, PHASE-0999, PHASE-9999).

    Zero padding varies across the fleet -- project-os-dev writes PHASE-999,
    your-health writes PHASE-0999 -- so padding is stripped first. At least THREE
    nines are required, which is what separates a sentinel from an ordinary
    sequential ID: the older test was `set(str(int(digits))) == {"9"}`, and
    `int("0009")` is 9, so it silently exempted ISS-0009, TASK-99 and every other
    nines-ending ID from counter integrity.
    """
    stripped = digits.lstrip("0") or "0"
    return len(stripped) >= 3 and set(stripped) == {"9"}


def load_allowed_status(root):
    """Overlay ALLOWED_STATUS with the repo's own STATUSES.md.

    STATUSES.md is explicitly per-repo customizable ("If a project needs
    different states, update this file"), so the repo's Allowed: lines are
    the source of truth; hardcoded defaults apply only for types the file
    does not define.
    """
    allowed = {k: set(v) for k, v in ALLOWED_STATUS.items()}
    path = root / "tools" / "instructions" / "STATUSES.md"
    if not path.is_file():
        return allowed
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return allowed
    current = None
    for line in text.splitlines():
        m = re.match(r"^##\s+`?\[\[(\w[\w-]*)\]\]`?", line.strip())
        if m:
            current = m.group(1).lower()
            continue
        if current and re.match(r"^-\s*Allowed\s*:", line.strip(), re.IGNORECASE):
            vals = set(re.findall(r"`([\w-]+)`", line))
            if vals:
                allowed[current] = vals
            current = None
    return allowed


RELATIONSHIP_FIELDS = (
    "parent", "features", "tasks", "issues", "requirements", "tests",
    "phases", "phase", "depends", "blocks", "mitigation_tasks", "workflows",
    "origin", "deferred", "implements", "supersedes", "superseded",
)

# Grandfather ledger (ISS-0007, ADR-0011 clause 3).
#
# Replaces the previous date heuristic (`FEATURE_REQ_GATE_FROM` compared against
# each note's `updated:`). That approach had two defects its own comment admitted:
# it keyed on when a note was last *edited*, not when the item closed, so editing
# a grandfathered note for any reason re-armed the gate on it — turning an
# unrelated typo fix into a build failure — and a stale or malformed `updated:`
# silently exempted an item the gate should have caught.
#
# The ledger is explicit instead: `tools/GRANDFATHERED.yaml` names the exact item
# IDs that were already violating a gate at the moment it was promoted to error.
# Those report as warnings (visible debt); everything else is an error, from the
# moment of promotion, with no dependence on dates. The ledger only shrinks —
# entries are deleted as the debt is paid — and a stale entry is inert.
#
# Generated by tools/scripts/grandfather.py.
GRANDFATHER_FILE = "tools/GRANDFATHERED.yaml"

#: ADR-0011 clause 2: a warning is legal ONLY as a dated migration state.
#: gate -> the date it becomes an error. Before it, findings warn; on/after, they
#: error (still subject to the grandfather ledger). A gate absent from this table
#: and not calling report.warn directly is already an error.
#:
#: `REVIEW` is here rather than promoted immediately because the fleet carries 207
#: findings (160 CHG, 47 TST) and clause 3 forbids promoting over debt. Narrowing
#: scope to CHG-* only would leave 160, so scope is not the lever — time is, and the
#: 90-day ceiling means a stalled migration fails the build instead of dissolving
#: back into permanent warning noise.
PROMOTIONS = {
    # ADR-0034's uniform gate: an acceptance test gates what it COVERS, like
    # any other test. Measured on the day it shipped: 0 findings in three of
    # the four suite repos and **6 in `your-sudoku`**, where FEAT-0025 is `done`
    # and six checks covering it have never been tested. Those are true, and
    # erroring on day one would take a green repo red for a rule it had no
    # chance to satisfy -- ADR-0011 clause 3, and the reason TEST-ENTRYPOINT
    # shipped the same way.
    "VERIFY-ACCEPTANCE": "2026-11-20",
    # ADR-0025 (project-os-dev): a test that carries a command: records no
    # verdict; CI is the verdict. Measured by the independent review the day it
    # shipped, 2026-09-03, with this check over the fleet's trees: 98 notes
    # draw it (your-trainer 69, of which 67 are `active` carrying only an
    # exit_code:; your-health 21; your-sudoku 4; project-os-dev 4 before it
    # stripped them; project-os-cockpit 0). By status alone 29 carried
    # passing/failing and 2 sat at ready. Erroring on day one would take four
    # repos red for a rule their notes were written before -- ADR-0011 clause 3.
    "COMMAND-VERDICT": "2026-12-02",
    "REVIEW": "2026-10-23",
    # Plans went unvalidated entirely until PLAN-STATE existed, so the
    # debt is pre-existing rather than newly introduced: 19 of 33 plans
    # in project-os-cockpit carry no status. Clause 3 forbids promoting
    # over debt, so this warns while the fleet is groomed.
    "PLAN-STATE": "2026-10-24",
    # Added 2026-08-14 with TEST-ENTRYPOINT and STATUS-TYPE themselves --
    # which shipped that morning as UNDATED warnings, under a comment
    # claiming "a warning with a promotion date, per ADR-0011". The
    # justification was written and the date was not, which is precisely the
    # permanent-warning tier ADR-0011 exists to forbid: "a check with no
    # cutover is promoted or deleted". Found by independent review the same
    # day, in the change that cited the rule.
    #
    # 43 findings across five repos at introduction, none in the repo that
    # had just fixed its own. 90 days is the ceiling clause 3 allows and the
    # debt is real but bounded -- a `command:` or a `kind: manual` per note.
    "TEST-ENTRYPOINT": "2026-11-12",
    # 4 findings across three repos, and every one is a note type somebody
    # invented without a status table. Cheaper to clear than TEST-ENTRYPOINT
    # and dated the same day for one cutover rather than two.
    "STATUS-TYPE": "2026-11-12",
    # ADR-0047 (project-os-dev): an issue says who reported it, and one that
    # waits on the owner states the question. Only issues created on or after
    # ISSUE_RULES_FROM are checked, so the fleet's existing issues are not
    # flagged; FEAT-0036 brings those up to the rule by hand. The month is for
    # repos that sync the template after the cutover. ISSUE-QUESTION reads
    # prose for "waits on the owner", which is a heuristic, so it warns for
    # the full 90 days ADR-0011 allows before it may error.
    "ISSUE-REPORTER": "2026-10-19",
    "ISSUE-QUESTION": "2026-12-17",
    # Ported from project-os-cockpit with its ledger and frontmatter checks
    # (project-os-dev FEAT-0037, TASK-0136). The cockpit had no findings; the
    # fleet had debt on 2026-09-18: your-trainer 649 LEDGER-FIELD (notes still
    # carrying verdict fields ADR-0037 moved into the ledger), 1 LEDGER-SEALED
    # and 9 NOTE-FRONTMATTER; NOTE-FRONTMATTER also in your-health (5),
    # project-os-dev (2), articles (1) and your-applications.com (1). Clause 3
    # forbids promoting over debt, so they warn for the 90 days it allows.
    "LEDGER-FIELD": "2026-12-17",
    "LEDGER-SEALED": "2026-12-17",
    "NOTE-FRONTMATTER": "2026-12-17",
    # project-os-dev ISS-0084. Measured over the fleet on 2026-09-24 before
    # shipping, each with debt somewhere, so each warns for the 90 days ADR-0011
    # clause 3 allows:
    #   TASK-MEMBERSHIP   20: your-health 8, project-os-cockpit 7, your-trainer 5
    #   FOCUS-MEMBERSHIP   2: your-applications.com 1, yourtrainer-mcp 1
    "TASK-MEMBERSHIP": "2026-12-23",
    # project-os-dev ISS-0052 (TASK-0164), measured 2026-09-25 over 13 repos:
    # 38 findings, every repo with at least one. The template seeded most of
    # them: its docs/INDEX.md lacked OBSIDIAN.md and TESTING.md, and the
    # CLAUDE.md template in ADAPTER.md lacked walk-procedure, MARKDOWN.md,
    # TESTING.md and WRITING.md; both are fixed in the same change.
    "INDEX-COVERAGE": "2026-12-24",
    # ISS-0052 (TASK-0165), same day: 9 undocumented fields in each repo that
    # has not merged the template's SCHEMAS.md since 2026-09-25 (13 in
    # project-os-cockpit, 14 in your-sudoku); 0 in the template.
    "FIELD-UNDOCUMENTED": "2026-12-24",
    # ISS-0052 (TASK-0166), same day: one finding in each of the 12 other repos,
    # all the same stale section name in TESTING.md, which the template fixes
    # and the next sync carries; 0 in the template.
    "CITATION": "2026-12-24",
    "FOCUS-MEMBERSHIP": "2026-12-23",
    # Ported from project-os-cockpit's validator (project-os-dev ISS-0068), where
    # they were written and dated for that repo alone. Measured over the fleet on
    # 2026-09-18 before porting, each with debt somewhere, so each warns for the
    # 90 days ADR-0011 clause 3 allows:
    #   STATUS-VALUE-NOTE  13: your-trainer 7 (change notes at `landed`),
    #                          your-health 5, project-os-dev 1
    #   CHECK-SUBJECT      41: your-trainer 34, your-sudoku 7
    #   SURFACE-ORPHAN     25: project-os-cockpit
    #   REVIEW-STALE       93: project-os-cockpit 61, your-trainer 11, your-health 10,
    #                          project-os-deck 6, project-os-dev 3, your-sudoku 2
    #   VERIFY-COMMAND      3: your-health, whose commands name six test classes
    #                          that no longer exist
    # RELEASE-PREPARING found nothing and errors from the start.
    "STATUS-VALUE-NOTE": "2026-12-17",
    "CHECK-SUBJECT": "2026-12-17",
    "SURFACE-ORPHAN": "2026-12-17",
    "REVIEW-STALE": "2026-12-17",
    "VERIFY-COMMAND": "2026-12-17",
}

#: Issues created before this date are not checked by ISSUE-REPORTER or
#: ISSUE-QUESTION (ADR-0047 landed in the template on 2026-09-18).
ISSUE_RULES_FROM = "2026-09-19"
#: REVIEW-ROUND checks only reviews dated on or after this. Some repos recorded
#: `review_round` before the field was defined, as a count of the long review
#: loops ADR-0028 ended (your-health TST-0023 records round 8). That is history,
#: not a violation of a two-round cap that did not exist yet.
REVIEW_ROUND_FROM = "2026-09-18"
REPORTED_BY_RE = re.compile(r"^(user:\S+|review|agent)$")


#: True under `--release`, the release check. There every finding of a rule
#: past its PROMOTIONS date is an error, and so are an expired waiver and a
#: linked manual test that is passing but stale. Those two are a date passing
#: on a note nobody changed, so they warn everywhere else (TASK-0236).
#:
#: At a commit, a push and in CI, a rule past its date splits its findings in
#: two (project-os-dev TASK-0234, which corrects TASK-0231). A finding the repo
#: already had when the date passed warns. A finding that appeared since is an
#: error. The repo's old findings are listed by `grandfather.py --old` under
#: `old:` in tools/GRANDFATHERED.yaml, which the pre-commit hook writes.
#:
#: Why old findings warn: on 2026-12-19 the validator failed in 11 of 27 repos,
#: ten of them with no change by anyone, because nine rules reached their date
#: at once and the pre-commit hook then refused every commit there. Decided
#: 2026-12-19: only a repo's old findings warn; a new finding must be fixed.
RELEASE_MODE = False


def dated_emit(report, strict):
    """`strict` (report.error or a grandfather-aware emitter) in a release
    check, report.warn otherwise: for a finding that a date alone can cause."""
    return strict if RELEASE_MODE else report.warn


def promotion_emit(report, gate, grandfathered, item_id, key=None):
    """report.warn or report.error for one finding of a rule in PROMOTIONS.

    - Before the rule's date the finding warns everywhere.
    - An `item_id` listed for the rule under `gates:` in GRANDFATHERED.yaml
      warns everywhere, the release check included.
    - After the date, in the release check, the finding is an error.
    - After the date, at a commit, a push and in CI, a finding listed for the
      rule under `old:` warns, and any other finding is an error.
    - A rule past its date with no `old:` list yet warns for every finding,
      so a date passing never turns a repo red by itself. The run then names
      the rule and says how to write its list.

    `key` is how the finding is written in the `old:` list; it defaults to
    `item_id`. It is a string, or a list of strings for a finding that names
    several things, such as an index missing three entries. Such a finding is
    old only when every one of its keys is listed, so a fourth missing entry
    makes it new. A finding with no key at all is always new: nothing could
    list it. Every call site passes one.
    """
    if key is None:
        key = item_id
    if not isinstance(key, (list, tuple, set)):
        key = [key]
    keys = [str(k) for k in key if k is not None]
    seen = getattr(report, "promoted", None)
    if seen is not None and keys:
        seen.setdefault(gate, set()).update(keys)
    if item_id is not None and item_id in grandfathered.get(gate, ()):
        return report.warn
    cutover = PROMOTIONS.get(gate)
    if cutover and _today().isoformat() < cutover:
        return report.warn
    if RELEASE_MODE:
        return report.error
    old = (getattr(report, "old", None) or {}).get(gate)
    if old is None:
        getattr(report, "unlisted", set()).add(gate)
        return report.warn
    if keys and all(k in old for k in keys):
        return report.warn
    return report.error

#: Default staleness window for MANUAL verification (ADR-0010 / REQ-0023).
#: Stated for readers in tools/instructions/STATUSES.md, "Two things that are
#: not statuses"; this is the implementation of that number.
DEFAULT_STALENESS_DAYS = 90


def surface_key(raw):
    """The join `cockpit.surface_coverage` performs, reproduced ([[ISS-0250]]).

    **The second implementation is forced and therefore guarded.** This file is
    stdlib-only and standalone -- it cannot import the cockpit -- so the join
    exists twice, which is [[REQ-0059]]'s forbidden shape unless something pins
    the two together. `test_the_rule_and_the_join_agree_on_normalisation`
    drives BOTH over the same strings and requires the same answer, rather than
    matching text in either.

    One function, used on both sides. Normalising the surface's title one way
    and the check's `area:` another is the defect the rule exists to report,
    committed by the rule itself.
    """
    return str(raw or "").strip().lower()


def _today():
    from datetime import date
    return date.today()


def _parse_date(raw):
    """Parse a YYYY-MM-DD prefix; None when absent or malformed."""
    from datetime import date
    text = str(raw or "").strip().strip('"').strip("'")[:10]
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        return None
    try:
        return date(int(text[0:4]), int(text[5:7]), int(text[8:10]))
    except ValueError:
        return None


def is_stale(fm, staleness_days):
    """True when a MANUAL test's last_verified has aged out.

    Only manual tests (no `command:`) can go stale: an executable test's status
    is re-derived by running it, so age carries no information about it.
    """
    if str((fm or {}).get("command", "") or "").strip():
        return False
    d = _parse_date((fm or {}).get("last_verified"))
    if d is None:
        return False
    return (_today() - d).days > staleness_days


#: Frontmatter keys a corpus uses to say who runs a test. `kind:` is the one
#: the template ships; the others are what real notes were found using.
MANUAL_DECLARATION_KEYS = ("automation", "kind", "mode", "method")


def _declares_manual(fm):
    """True when a test note SAYS a person performs it (TEST-ENTRYPOINT).

    Deliberately narrow: only an explicit declaration exempts a note. Silence
    does not, because silence is what the gate exists to find -- a note that
    declares nothing reads as automated everywhere else in the system and then
    turns out to have no way to run.

    The accepted spellings match what the corpus actually writes rather than one
    canonical key, the same lesson ADR-0006 recorded: a check follows what is
    written, not what it wishes were written.
    """
    for key in MANUAL_DECLARATION_KEYS:
        if "manual" in str((fm or {}).get(key, "") or "").lower():
            return True
    return False


def load_grandfathered(root):
    """gate name -> set of item IDs exempted from that gate at promotion time."""
    path = root / GRANDFATHER_FILE
    if not path.is_file():
        return {}
    try:
        data = load_yaml(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    gates = (data or {}).get("gates") if isinstance(data, dict) else None
    out = {}
    if isinstance(gates, dict):
        for gate, entries in gates.items():
            if isinstance(entries, dict):
                out[str(gate)] = set(entries.keys())
            elif isinstance(entries, list):
                out[str(gate)] = {str(e).split(":")[0].strip() for e in entries if e}
    return out


def load_old_findings(root):
    """rule -> set of finding keys, from the `old:` section of GRANDFATHERED.yaml.

    A rule appears only when it has a list, even an empty one: a rule with no
    list warns for every finding, and a rule with an empty list errors for
    every finding (promotion_emit). `grandfather.py --old` writes the lists.
    """
    path = root / GRANDFATHER_FILE
    if not path.is_file():
        return {}
    try:
        data = load_yaml(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    old = (data or {}).get("old") if isinstance(data, dict) else None
    out = {}
    if isinstance(old, dict):
        for gate, entries in old.items():
            if isinstance(entries, dict):
                entries = list(entries.keys())
            elif not isinstance(entries, list):
                entries = []       # `RULE:` with nothing after it is an empty list
            keys = {str(e) for e in entries if e is not None}
            # Without PyYAML the subset parser leaves a single-quoted '' doubled.
            out[str(gate)] = keys | {k.replace("''", "'") for k in keys}
    return out


# RESOLVED_STATUSES moved up beside ALLOWED_STATUS and the other status tables,
# where validate_status_tables can check it (ISS-0011).

# metrics.counts definitions live in tools/instructions/SNAPSHOT.md ("Metrics")
METRIC_PREFIXES = {"FEAT", "TASK", "ISS", "PHASE", "TST", "RISK", "REL", "ADR", "REQ"}


def compute_metric_counts(items, note_index, claimants=None):
    """Counts over all notes in docs/ (the archive) plus snapshot items; snapshot status wins where both exist."""
    statuses = {}
    fields = {}   # id -> the note's frontmatter, for the field counts
    waived = set()
    for coll in (items.values() if isinstance(items, dict) else []):
        if not isinstance(coll, dict):
            continue
        for item_id, entry in coll.items():
            if isinstance(entry, dict) and str(entry.get("status", "") or ""):
                statuses[item_id] = str(entry.get("status", "") or "")
            if isinstance(entry, dict) and str(entry.get("verification_waiver", "") or "").strip():
                waived.add(item_id)
    # The archive fallback must use only notes that genuinely CLAIM an id.
    # `note_index` matches IDs as SUBSTRINGS, so a composite filename like
    # CHG-20260525-FEAT-0009-Chrome-Polish.md is indexed under FEAT-0009 and,
    # sorting first, lends a change note's `merged` to a feature. Pruning
    # FEAT-0009's entry then let that manufactured claim decide the count, and
    # features_done fell by one against a note that says `done`.
    # `note_statuses` was taught this lesson; this counter was not. Rejecting
    # the impostor is not enough on its own -- it holds the index slot, so the
    # REAL note is absent from `note_index` under that id and the item would
    # then be counted by nobody. `claimants` knows which file actually claims
    # an id, so it supplies the status and the index is the fallback.
    for nid, paths in (claimants or {}).items():
        if len(paths) != 1:
            continue
        # ISS-0035: note_index already holds this parse whenever it indexed the
        # same file; re-parsing every note cost 4.9 s of 31 s in your-trainer.
        indexed = (note_index or {}).get(nid)
        if indexed and indexed[0] == paths[0]:
            fm = indexed[1] or {}
        else:
            fm = parse_frontmatter(paths[0]) or {}
        fields.setdefault(nid, fm)
        st = str(fm.get("status", "") or "").strip()
        if st:
            statuses.setdefault(nid, st)
    for nid, (_path, fm) in note_index.items():
        claimed = str((fm or {}).get("id", "") or "").strip()
        if claimed and claimed != nid:
            continue
        statuses.setdefault(nid, str((fm or {}).get("status", "") or ""))
        fields.setdefault(nid, fm or {})
    # Acceptance tests are excluded from every metric (ADR-0030, carried into
    # ADR-0031): *"a count of acceptance rows on the overview is a number
    # nobody acts on"*. That refusal used to be free, because a check carried
    # a `CHK-` prefix and no metric named it; the renumber into the `TST-`
    # space undid it silently and `tests_total` went 43 -> 77 here, with the
    # overview's *Tests passing* tile reading 40/77 instead of 40/43 -- and it
    # would read ~18/597 in `your-trainer`. Found by independent review.
    acceptance_ids = {
        nid for nid, (_path, _fm) in (note_index or {}).items()
        if str((_fm or {}).get("level", "") or "").strip().lower() == "acceptance"
    }
    by_prefix = {}
    for the_id, status in statuses.items():
        if the_id in acceptance_ids:
            continue
        m = ID_RE.match(the_id)
        if m and m.group(1) in METRIC_PREFIXES:
            by_prefix.setdefault(m.group(1), []).append(status)

    def count(prefix, allowed=None):
        vals = by_prefix.get(prefix, [])
        return len(vals) if allowed is None else sum(1 for s in vals if s in allowed)

    counts = {
        name: count(prefix, None if allowed is None else set(allowed))
        for name, (prefix, allowed) in METRIC_STATUS_FILTERS.items()
    }
    # Counts that read a FIELD rather than a status (project-os-dev ISS-0020,
    # ISS-0021). Like every metric, a repo gets one only by listing its key in
    # metrics.counts. `tests_executable` + `tests_manual` = `tests_total`.
    tests = [the_id for the_id in statuses
             if the_id not in acceptance_ids
             and (ID_RE.match(the_id) or [None, None])[1] == "TST"]
    counts["tests_executable"] = sum(
        1 for t in tests if str(fields.get(t, {}).get("command", "") or "").strip())
    counts["tests_manual"] = len(tests) - counts["tests_executable"]
    waived |= {nid for nid, fm in fields.items()
               if str(fm.get("verification_waiver", "") or "").strip()}
    counts["waivers_outstanding"] = len(waived)
    return counts
def fix_metrics(root):
    """Rewrite metrics.counts values in SNAPSHOT.yaml to the computed counts, preserving formatting."""
    snap_path = root / "SNAPSHOT.yaml"
    text = snap_path.read_text(encoding="utf-8")
    snap = load_yaml(text)
    if not isinstance(snap, dict):
        return []
    _idx, _cl = build_note_index(root / "docs")
    computed = compute_metric_counts(snap.get("items") or {}, _idx, _cl)
    lines = text.splitlines(keepends=True)
    changes = []
    in_metrics = in_counts = False
    counts_indent = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        if re.match(r"^metrics:\s*(#.*)?$", line):
            in_metrics = True
            continue
        if in_metrics and re.match(r"^\S", line):
            break  # next top-level key
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if in_metrics and re.match(r"^\s+counts:\s*(#.*)?$", line):
            in_counts, counts_indent = True, indent
            continue
        if in_counts:
            if indent <= counts_indent:
                in_counts = False
                continue
            m = re.match(r"^(\s*)([\w-]+):\s*(-?\d+)\s*(#.*)?$", line)
            if m and m.group(2) in computed and int(m.group(3)) != computed[m.group(2)]:
                trailing = (" " + m.group(4)) if m.group(4) else ""
                lines[i] = "%s%s: %d%s\n" % (m.group(1), m.group(2), computed[m.group(2)], trailing)
                changes.append("%s: %s -> %d" % (m.group(2), m.group(3), computed[m.group(2)]))
    if changes:
        snap_path.write_text("".join(lines), encoding="utf-8")
    return changes


# ---------------------------------------------------------------- YAML subset
def _strip_comment(line):
    out, quote = [], None
    for ch in line:
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
    return "".join(out).rstrip()


def _scalar(tok):
    tok = tok.strip()
    if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in "\"'":
        return tok[1:-1]
    if tok in ("true", "True"):
        return True
    if tok in ("false", "False"):
        return False
    if tok in ("", "~", "null"):
        return ""
    return tok


def _inline_list(tok):
    inner = tok.strip()[1:-1].strip()
    if not inner:
        return []
    return [_scalar(p) for p in re.split(r",(?![^\[]*\])", inner)]


def parse_yaml_subset(text):
    """Parse the constrained YAML subset used by SNAPSHOT.yaml and frontmatter."""
    root, stack = {}, [(-1, {})]
    stack[0] = (-1, root)
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        raw = _strip_comment(lines[i])
        i += 1
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1] if stack else root
        if line.startswith("- "):
            if not isinstance(parent, list):
                continue  # tolerate; fallback parser is best-effort on lists-of-maps
            parent.append(_scalar(line[2:]))
            continue
        m = re.match(r"^([^:]+):\s*(.*)$", line)
        if not m:
            continue
        key, val = _scalar(m.group(1)), m.group(2).strip()
        if not isinstance(parent, dict):
            continue
        if val == "":
            # look ahead: dash list or nested mapping
            child = None
            for j in range(i, len(lines)):
                nxt = _strip_comment(lines[j])
                if not nxt.strip():
                    continue
                nind = len(nxt) - len(nxt.lstrip(" "))
                if nind <= indent:
                    break
                child = [] if nxt.strip().startswith("- ") else {}
                break
            if child is None:
                parent[key] = ""
            else:
                parent[key] = child
                stack.append((indent, child))
        elif val.startswith("["):
            parent[key] = _inline_list(val)
        else:
            parent[key] = _scalar(val)
    return root


def _yaml_loader():
    """PyYAML's C loader when libyaml is present, else its Python one.

    Both build values with SafeConstructor, so a date is a date either way;
    the C loader parses a large repo's notes about 13 times faster
    (project-os-dev ISS-0093: 3,120 notes in 0.32 s against 4.2 s).
    """
    import yaml  # type: ignore
    return getattr(yaml, "CSafeLoader", None) or yaml.SafeLoader


def load_yaml(text):
    try:
        import yaml  # type: ignore
        return yaml.load(text, Loader=_yaml_loader())
    except Exception:
        return parse_yaml_subset(text)


def load_snapshot_yaml(text):
    """Parse SNAPSHOT.yaml, and raise when it does not parse (project-os-dev ISS-0070).

    `load_yaml` falls back to the lenient subset parser on *any* error, which
    is right for a machine without PyYAML and wrong for a snapshot with a
    syntax error: the subset parser read a broken snapshot without complaint,
    so the validator and `sync-snapshot.py --check` both passed it. Here the
    fallback is taken only when PyYAML is not installed.
    """
    try:
        import yaml  # type: ignore
    except ImportError:
        return parse_yaml_subset(text)
    return yaml.load(text, Loader=_yaml_loader())


def _parse_frontmatter_file(path):
    return _parse_frontmatter_strict(path)[0]


def _parse_frontmatter_strict(path):
    """(frontmatter, strict) for one note.

    `strict` is True when PyYAML itself parsed exactly the text that
    NOTE-FRONTMATTER checks, so that check need not parse the note a second
    time. On your-trainer the second parse was 0.6 s of a cold 2.1 s run
    (project-os-dev ISS-0093). It is False whenever that is not certain: no
    PyYAML, a parse error (the subset parser then answers), or a note whose
    first `---` is not alone on its line or whose next `---` is not the
    closing one, where the two checks read different text.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None, False
    if not text.startswith("---"):
        return None, False
    end = text.find("\n---", 3)
    if end == -1:
        return None, False
    body = text[4:end]
    same_text = text[3:4] == "\n" and text.find("---", 3) == end + 1
    try:
        import yaml  # type: ignore
        return (yaml.load(body, Loader=_yaml_loader()) or {}), same_text
    except Exception:
        return (parse_yaml_subset(body) or {}), False


# ---------------------------------------------------------- the note cache
#: project-os-dev ISS-0093. The validator, release-test.py and sync-snapshot.py
#: all parse through `parse_frontmatter`, and one validator run used to parse
#: each of your-trainer's 3,150 notes about five times. Each note is now parsed
#: once per process, and the result is kept on disk between runs, keyed by
#: path, size and mtime, so a run re-reads only notes that changed. The cache
#: is discarded whenever this file changes (its hash is in the key), lives
#: outside the repository, and is never trusted when unreadable.
#: PROJECT_OS_NO_CACHE=1 turns the disk cache off.
import atexit as _atexit
import pickle as _pickle
import hashlib as _hashlib
import datetime as _dt
import tempfile as _tempfile

_NOTE_CACHE = {}          # cache file -> {"dirty": bool, "entries": {path: [size, mtime, value]}}
_CACHE_TAG = None


def _cache_tag():
    global _CACHE_TAG
    if _CACHE_TAG is None:
        try:
            import yaml  # type: ignore
            libyaml = bool(getattr(yaml, "__with_libyaml__", False))
        except ImportError:
            libyaml = None
        _CACHE_TAG = _hashlib.sha1(Path(__file__).read_bytes() + repr(libyaml).encode()).hexdigest()[:16]
    return _CACHE_TAG


def _to_json(value):
    if isinstance(value, _dt.datetime):
        return {"__datetime__": value.isoformat()}
    if isinstance(value, _dt.date):
        return {"__date__": value.isoformat()}
    if isinstance(value, dict):
        return {str(k): _to_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_json(v) for v in value]
    return value


def _from_json(value):
    if isinstance(value, dict):
        if set(value) == {"__date__"}:
            return _dt.date.fromisoformat(value["__date__"])
        if set(value) == {"__datetime__"}:
            return _dt.datetime.fromisoformat(value["__datetime__"])
        return {k: _from_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_json(v) for v in value]
    return value


_CACHE_FILES = {}


def _cache_file_for(key):
    """One cache file per repository: the folder that holds `docs/`."""
    marker = os.sep + "docs" + os.sep
    root = key.split(marker, 1)[0] if marker in key else os.path.dirname(key)
    found = _CACHE_FILES.get(root)
    if found is None:
        digest = _hashlib.sha1(str(Path(root).resolve()).encode()).hexdigest()[:16]
        found = _CACHE_FILES[root] = Path(_tempfile.gettempdir()) / "project-os-note-cache" / ("%s.json" % digest)
    return found


def _cache_for(cache_file):
    cache = _NOTE_CACHE.get(cache_file)
    if cache is None:
        cache = {"dirty": False, "entries": {}}
        if os.environ.get("PROJECT_OS_NO_CACHE") != "1":
            try:
                data = json.loads(cache_file.read_text(encoding="utf-8"))
                if data.get("tag") == _cache_tag():
                    cache["entries"] = data.get("entries") or {}
            except (OSError, ValueError, AttributeError):
                pass
        _NOTE_CACHE[cache_file] = cache
    return cache


@_atexit.register
def _save_note_caches():
    if os.environ.get("PROJECT_OS_NO_CACHE") == "1":
        return
    for cache_file, cache in _NOTE_CACHE.items():
        if not cache["dirty"]:
            continue
        try:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            tmp = cache_file.with_suffix(".%d.tmp" % os.getpid())
            tmp.write_text(json.dumps({"tag": _cache_tag(), "entries": cache["entries"]}), encoding="utf-8")
            os.replace(tmp, cache_file)
        except (OSError, TypeError, ValueError):
            pass


def cached_note_value(path, kind, compute):
    """compute(path), cached like the frontmatter under `kind` (ISS-0093)."""
    try:
        st = path.stat()
    except OSError:
        return compute(path)
    key = os.path.abspath(path) + "#" + kind
    cache = _cache_for(_cache_file_for(os.path.abspath(path)))
    hit = cache["entries"].get(key)
    if hit and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
        return _from_json(hit[2])
    value = compute(path)
    try:
        cache["entries"][key] = [st.st_size, st.st_mtime_ns, _to_json(value)]
        json.dumps(cache["entries"][key])
        cache["dirty"] = True
    except (TypeError, ValueError):
        cache["entries"].pop(key, None)
    return value


def _frontmatter_entry(path):
    """[size, mtime, value as JSON, strict] for a note, from the cache or a parse."""
    try:
        st = path.stat()
    except OSError:
        return None
    key = os.path.abspath(path)
    cache = _cache_for(_cache_file_for(key))
    hit = cache["entries"].get(key)
    if hit and len(hit) == 4 and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
        return hit
    value, strict = _parse_frontmatter_strict(path)
    entry = [st.st_size, st.st_mtime_ns, _to_json(value), strict]
    try:
        json.dumps(entry)
        cache["entries"][key] = entry
        cache["dirty"] = True
    except (TypeError, ValueError):
        cache["entries"].pop(key, None)   # a value JSON cannot hold is simply not cached
    return entry


_DECODED = {}             # (path, size, mtime) -> the frontmatter, pickled


def parse_frontmatter(path):
    """A note's frontmatter, parsed at most once per process and cached on disk.

    Every call returns a fresh copy, so a caller that changes the dict cannot
    change what the next caller reads. The validator asks for each note about
    five times, so the copy comes from a pickle, which is several times faster
    than decoding the cached JSON again.
    """
    entry = _frontmatter_entry(path)
    if entry is None:
        return None
    key = (os.path.abspath(path), entry[0], entry[1])
    blob = _DECODED.get(key)
    if blob is not None:
        return _pickle.loads(blob)
    value = _from_json(entry[2])
    try:
        _DECODED[key] = _pickle.dumps(value, protocol=_pickle.HIGHEST_PROTOCOL)
    except Exception:  # noqa: BLE001 -- a value pickle cannot hold is decoded each time
        pass
    return value


def frontmatter_is_strict_yaml(path):
    """True when PyYAML parsed this note's frontmatter as NOTE-FRONTMATTER reads it."""
    entry = _frontmatter_entry(path)
    return bool(entry and entry[3])


# ------------------------------------------------------------------ helpers
def extract_ids(value):
    """Pull canonical IDs out of scalars, wikilinks, or lists thereof."""
    found = []
    if value is None:
        return found
    items = value if isinstance(value, list) else [value]
    for it in items:
        if not isinstance(it, str):
            continue
        for m in ID_RE.finditer(it):
            found.append("%s-%s" % (m.group(1), m.group(2)))
    return found


def note_type(fm):
    t = fm.get("type", "") if isinstance(fm, dict) else ""
    if isinstance(t, str):
        return t.strip().strip("\"'").strip("[]").lower()
    return ""


def has_value(v):
    """True when a frontmatter/snapshot field holds real content (not None/''/[])."""
    if v is None:
        return False
    if isinstance(v, list):
        return any(str(x).strip() for x in v)
    return bool(str(v).strip())


UNCHECKED_RE = re.compile(r"^\s*[-*+]\s*\[\s\]")
CHECKED_RE = re.compile(r"^\s*[-*+]\s*\[[xX]\]")
#: A criterion reconciled rather than delivered — cut, descoped, or shipped in a
#: reduced form. Counts as a verification record (something was decided and written
#: down), which is why PHASE-BOXES must not report an all-`[~]` phase as having
#: "no exit criteria": that phase recorded every criterion, it just delivered none.
RECONCILED_RE = re.compile(r"^\s*[-*+]\s*\[~\]")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


def count_acceptance_boxes(path, heading=r"Acceptance\b", require_heading=False, with_reconciled=False):
    """Count (unticked, ticked) criteria in a note's criteria section.

    `heading` selects the section: requirements use "Acceptance Criteria", phases
    use "Exit Criteria" (PHASE-BOXES). Neither counts `- [~]`, which both note
    types use for a criterion that was reconciled or cut rather than delivered.

    Fenced code blocks are skipped entirely: a `# comment` inside a fence must not be
    read as a heading that ends the section, and a `- [ ]` inside one is not a criterion.
    Falls back to the whole body when the note has no matching heading, unless
    `require_heading` — phase notes carry unrelated checklists in other sections, so
    PHASE-BOXES must not read a planning checklist as an exit criterion.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return (0, 0)
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4:]
    section, seen_section, in_fence, body = [], False, False, []
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        body.append(line)
        if re.match(r"^#{1,6}\s", line):
            if re.match(r"^#{1,6}\s+%s" % heading, line, re.IGNORECASE):
                seen_section, section = True, []
                continue
            if seen_section:
                break  # next heading ends the section
        if seen_section:
            section.append(line)
    if require_heading and not seen_section:
        return (0, 0, 0) if with_reconciled else (0, 0)
    scan = section if seen_section else body
    counts = (sum(1 for l in scan if UNCHECKED_RE.match(l)),
              sum(1 for l in scan if CHECKED_RE.match(l)))
    if with_reconciled:
        return counts + (sum(1 for l in scan if RECONCILED_RE.match(l)),)
    return counts


#: The day each content rule reached the template (its first commit in
#: project-os). A note that was finished before its rule arrived is not judged
#: by it: nobody goes back to rewrite a closed note for a later rule, so every
#: run printed those findings and every reader learned to skip them. On
#: your-trainer they were 315 of 1,139 findings (project-os-dev ISS-0094,
#: ADR-0048). Structural checks are not listed and judge every note.
RULE_ARRIVED = {
    "REQ-BOXES": "2026-07-24",
    "FEATURE-REQ": "2026-07-24",
    "VERIFY-ACCEPTANCE": "2026-08-18",
    "FEATURE-UNCOVERED": "2026-08-25",
    "REVIEW-STALE": "2026-09-18",
}
#: OWNER-WORDS (WRITING.md, "No words of a person"; project-os-dev ADR-0051): a
#: note states what was decided or reported in plain words. It is an error in a
#: note created or updated on or after the day the rule reached the repo, and is
#: only counted in the others, so a sync does not turn a repo red.
WORDS_RULE_FROM = "2027-01-01"
_PAST_VERBS = (
    "said|asked|wrote|answered|replied|wanted|wished|chose|decided|requested|told|"
    "preferred|liked|complained|reported|confirmed|agreed|picked|noticed|insisted|suggested"
)
#: Not "decides", "chooses" or "confirms": "Robin decides whether 1.0 waits"
#: names an open decision and reports nothing anybody said.
_PRESENT_VERBS = "says|asks|writes|wants|wishes|requests|tells|prefers|likes"
_RECORD_LINE_RE = re.compile(r"^\s*(?:>\s*)*→\s*(?:Accept|Decline)\s*—")
_QUOTE_CALLOUT_RE = re.compile(r"^\s*(?:>\s*)+\[!quote\][+-]?\s*As reported", re.I)
_QUOTED_RES = (
    re.compile(r'\\"(.*?)\\"'),
    re.compile(r'"([^"]*)"|“([^”]*)”'),
    #: Single quotes, as in a YAML list item. A letter before the opening mark
    #: or after the closing one means it is an apostrophe.
    re.compile(r"(?<!\w)'([^']+)'(?!\w)|(?<!\w)‘([^’]+)’(?!\w)"),
)
_SENTENCE_END_RE = re.compile(
    r"(?<!\be\.g)(?<!\bi\.e)(?<!\bvs)[.!?][\"”')*_]*\s+(?=[\"“*_(]*[A-Z0-9])")


def _owner_names(frontmatters):
    """The names in `owner: user:<name>` fields, which are the people's names."""
    names = set()
    for fm in frontmatters:
        owner = fm.get("owner")
        for value in owner if isinstance(owner, list) else [owner]:
            m = re.match(r"^user:\s*([A-Za-z][\w.'-]*(?: [A-Z][\w'-]*)*)\s*$", str(value or ""))
            if m and m.group(1).lower() not in ("name", "you"):
                names.add(m.group(1))
    return names


def _word_patterns(names):
    """(any person, a person followed by a verb of saying or wishing).

    "the owner" takes only past verbs: "when the owner asks" states a rule, and
    "the owner asked" reports what somebody did.
    """
    named = "|".join(sorted((re.escape(n) for n in names), key=len, reverse=True))
    #: A capitalised word after a name is its surname.
    named = r"(?:%s)(?-i:\s+[A-Z][a-z]+)??" % named if named else ""
    person = r"\b(?:the owner%s)\b" % ("|" + named if named else "")
    helpers = r"(?:\s+(?:has|had|have|also|then|first|later|again|himself|herself|never|once)){0,2}\s+"
    said = [r"\bthe owner%s(?:%s)\b" % (helpers, _PAST_VERBS),
            r"\b(?:said|asked for|wanted|chosen|requested)\s+by\s+" + person]
    if named:
        said.append(r"\b%s%s(?:%s|%s)\b" % (named, helpers, _PAST_VERBS, _PRESENT_VERBS))
    return re.compile(person, re.I), re.compile("|".join(said), re.I)


def _quote_after_name(line, person):
    """True when a name is followed, in the same sentence, by four quoted words
    or more that a colon, a comma or a dash introduces, or that stand right
    after the name. A screen text further on in a sentence has none of those
    before it."""
    quotes = []
    for pattern in _QUOTED_RES:
        for m in pattern.finditer(line if pattern is _QUOTED_RES[0] else line.replace('\\"', "__")):
            inside = next(g for g in m.groups() if g is not None)
            # A quotation that names the person is a heading or the next entry of a list.
            if person.search(inside):
                continue
            if sum(1 for w in inside.split() if any(c.isalpha() for c in w)) >= 4:
                quotes.append(m.start())
    for name in person.finditer(line):
        for start in quotes:
            if start < name.end():
                continue
            between = line[name.end():start]
            if _SENTENCE_END_RE.search(between):
                continue
            in_bracket = between.count("(") > between.count(")") - (1 if between.startswith(")") else 0)
            if ((re.search(r"[:,—–]\s*[*_]*$", between) and not re.search(r'["”]\s*,\s*$', between)
                 and not in_bracket)
                    or re.match(r"^(?:['’]s)?(?:\s+[^\W\d_]+){0,2}\s*[*_]*$", between)):
                return True
    return False


def owner_words_in(text, person, said):
    """[(line number, what was found)] for one note. Code is not anybody's words."""
    found = []
    fence = None
    for number, line in enumerate(text.split("\n"), 1):
        mark = FENCE_RE.match(line.lstrip("> \t"))
        if mark:
            fence = None if fence == mark.group(1) else (fence or mark.group(1))
            continue
        if fence:
            continue
        plain = re.sub(r"`[^`]*`", lambda m: "_" * len(m.group(0)), line)
        if _QUOTE_CALLOUT_RE.match(plain):
            found.append((number, "keeps a quoted report in a callout"))
        elif _RECORD_LINE_RE.match(plain):
            found.append((number, "keeps a decision record line as it was typed"))
        elif said.search(plain):
            found.append((number, "says what a person said or wished"))
        elif _quote_after_name(plain, person):
            found.append((number, "quotes a person"))
    return found


def validate_owner_words(root, docs_dir, report):
    """OWNER-WORDS over every note under docs/ (see WORDS_RULE_FROM)."""
    notes = []
    for path in sorted(docs_dir.rglob("*.md")):
        if "__templates__" in path.parts or "__bases__" in path.parts:
            continue
        notes.append((path, parse_frontmatter(path) or {}))
    person, said = _word_patterns(_owner_names(fm for _p, fm in notes))
    arrived = rule_arrived_here(root, "OWNER-WORDS", WORDS_RULE_FROM)
    for path, fm in notes:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        findings = owner_words_in(text, person, said)
        if not findings:
            continue
        changed = max(str(fm.get(key) or "")[:10] for key in ("created", "updated"))
        if not (re.match(r"^\d{4}-\d{2}-\d{2}$", changed) and changed >= arrived):
            report.old_words += len(findings)
            continue
        rel = path.relative_to(root).as_posix()
        name = str(fm.get("id") or "").strip() or rel
        for number, what in findings:
            report.error("OWNER-WORDS", "%s %s (%s:%d); state it in plain words "
                         "(WRITING.md, \"No words of a person\")" % (name, what, rel, number))


_FINDING_ID = re.compile(r"^([A-Z]+-\d+[A-Za-z]?)\b")
#: What the validator still says about an archived note (ISS-0091): whether it
#: parses, whether its id is unique and counted, and whether links resolve.
#: Everything else about a finished, released ticket is history.
STRUCTURAL_CODES = frozenset({
    "NOTE-FRONTMATTER", "NOTE-DUP-ID", "NOTE-STATUS", "STATUS-VALUE", "COUNTER",
    "LINK", "DANGLING-LINK", "ITEM-FILE", "ITEM-ID", "ITEM-TYPE", "ITEM-SHAPE",
    "FRONTMATTER-TYPO",
})
ARCHIVE_DIR = "docs/archive/"


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []
        #: Set by validate() once the notes are read: (code, msg) -> True when
        #: the finding is about a note finished before its rule arrived.
        self.predates = None
        self.predating = {}
        #: OWNER-WORDS findings in notes not changed since the rule arrived.
        self.old_words = 0
        #: Ids of notes under docs/archive/, set by validate() (ISS-0091).
        self.archived = set()
        self.archived_hidden = 0
        #: Ids of notes finished when the last release went out, and its tag
        #: (TASK-0184).
        self.released = set()
        self.release_tag = ""
        self.released_hidden = 0
        #: The `old:` lists from tools/GRANDFATHERED.yaml, set by validate():
        #: rule -> the keys of the findings the repo had when its date passed.
        #: A rule with no list is absent (promotion_emit, TASK-0234).
        self.old = {}
        #: rule -> the keys of every finding of it this run, which is what
        #: `grandfather.py --old` records.
        self.promoted = {}
        #: Rules past their date that drew a finding and have no `old:` list.
        self.unlisted = set()

    def _skip(self, code, msg):
        if code not in STRUCTURAL_CODES and code != "FROZEN-EDIT" and (self.archived or ARCHIVE_DIR in msg):
            m = _FINDING_ID.match(msg)
            if ARCHIVE_DIR in msg or (m and m.group(1) in self.archived):
                self.archived_hidden += 1
                return True
        if self.released and code not in STRUCTURAL_CODES and code != "FROZEN-EDIT":
            m = _FINDING_ID.match(msg)
            if m and m.group(1) in self.released:
                self.released_hidden += 1
                return True
        if self.predates is not None and self.predates(code, msg):
            self.predating[code] = self.predating.get(code, 0) + 1
            return True
        return False

    def error(self, code, msg):
        if self._skip(code, msg):
            return
        self.errors.append("ERROR [%s] %s" % (code, msg))

    def warn(self, code, msg):
        if self._skip(code, msg):
            return
        self.warnings.append("WARN  [%s] %s" % (code, msg))


def rule_arrived_here(root, code, template=None):
    """The day `code` reached this repo: the later of the template's date and
    the first commit of this repo's own validate-docs.py that contains it.

    A rule reaches a repo when the template is synced there, often weeks after
    it was written. The git lookup is cached with this file, so it runs once
    per template update.
    """
    template = template or RULE_ARRIVED.get(code, "")
    script = Path(root) / "tools" / "scripts" / "validate-docs.py"
    if not script.is_file():
        return template

    def first_commit(_path):
        out = _git_out(root, "log", "-S", '"%s"' % code, "--reverse", "--format=%ad",
                       "--date=short", "--", "tools/scripts/validate-docs.py")
        return (out or "").split("\n", 1)[0].strip()
    #: An empty answer means the sync is not committed yet. The cache is keyed
    #: on the script, which the commit does not change, so ask again.
    here = cached_note_value(script, "arrived-" + code, first_commit) or first_commit(script)
    return max(template, here) if here else template


def predates_rule(note_index, root=None):
    """A judge for Report: is this finding about a note finished before its rule?

    Every rule in RULE_ARRIVED names its note first. A note is finished when its
    status resolves it for its type (PHASE_RESOLVED), and it was finished by
    the date in its `updated:` field, the last day anyone changed it. The rule
    arrived on the later of its template date and the day it reached this repo.
    """
    arrived_at = {}

    def judge(code, msg):
        if code not in RULE_ARRIVED:
            return False
        if code not in arrived_at:
            arrived_at[code] = rule_arrived_here(root, code) if root is not None else RULE_ARRIVED[code]
        arrived = arrived_at[code]
        if not arrived:
            return False
        m = _FINDING_ID.match(msg)
        entry = note_index.get(m.group(1)) if m else None
        if entry is None:
            return False
        fm = entry[1] or {}
        if str(fm.get("status", "")).strip() not in PHASE_RESOLVED.get(note_type(fm), ()):
            return False
        updated = str(fm.get("updated") or fm.get("created") or "")[:10]
        #: On or before: a note last touched on the day its rule arrived was
        #: touched by that rule's own rollout. your-trainer's REQ-0142 was
        #: implemented on 2026-07-05, and its `updated:` is 2026-07-24, the
        #: day REQ-BOXES arrived there with a bulk edit of every requirement.
        return bool(re.match(r"^\d{4}-\d{2}-\d{2}$", updated)) and updated <= arrived
    return judge


# ------------------------------------------------------------------ checks
#: Set by validate() so validate_plan_notes can resolve a plan's parent
#: feature without a second walk of docs/.
NOTE_INDEX_FOR_PLANS = {}


_NOTE_INDEX_MEMO = {}


def invalidate_note_index():
    """Forget the per-process note index; a tool that writes notes calls this."""
    _NOTE_INDEX_MEMO.clear()


def _docs_fingerprint(docs_dir):
    """Every note's path, size and mtime: what the index was built from."""
    out = []
    stack = [str(docs_dir)]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                stack.append(entry.path)
            elif entry.name.endswith(".md"):
                try:
                    st = entry.stat()
                except OSError:
                    continue
                out.append((entry.path, st.st_size, st.st_mtime_ns))
    return hash(tuple(sorted(out)))


def build_note_index(docs_dir):
    """build_note_index, rebuilt only when a note under docs_dir changed.

    sync-snapshot.py asked for it five times in one run (statuses twice,
    titles, the reverse lists, the back-pointers): 0.5 s of a warm run on
    your-trainer (project-os-dev ISS-0093). The result is kept with the path,
    size and mtime of every note, and a call that finds any of them changed
    rebuilds it: a tool that writes notes and asks again gets what is on disk
    (the cockpit's migrate-fleet-validator.py does exactly that). The dicts are
    copied, so a caller that edits them edits its own.
    """
    key = str(Path(docs_dir).resolve())
    stamp = _docs_fingerprint(docs_dir)
    held = _NOTE_INDEX_MEMO.get(key)
    if held is None or held[0] != stamp:
        held = _NOTE_INDEX_MEMO[key] = (stamp, _build_note_index(docs_dir))
    index, claimants = held[1]
    return dict(index), {k: list(v) for k, v in claimants.items()}


def _build_note_index(docs_dir):
    """Map ID -> (path, frontmatter) for every note in docs/ with an ID.

    Also returns claimants: ID -> [paths], every file declaring that ID. The
    index keeps only the first claimant (setdefault), which is why a second
    note reusing an ID used to be invisible to every check downstream — see
    NOTE-DUP-ID.
    """
    index = {}
    claimants = {}
    if not docs_dir.is_dir():
        return index, claimants
    for path in sorted(docs_dir.rglob("*.md")):
        if "__templates__" in path.parts or "__bases__" in path.parts:
            continue
        fm = parse_frontmatter(path)
        ids = set()
        if isinstance(fm, dict) and isinstance(fm.get("id"), str):
            ids.update(extract_ids(fm["id"]))
        m = ID_RE.match(path.name)
        if m:
            ids.add("%s-%s" % (m.group(1), m.group(2)))
        for i in ids:
            index.setdefault(i, (path, fm if isinstance(fm, dict) else {}))
        # Claiming an ID means *being* that note, which is stricter than the
        # index's substring matching: composite IDs legitimately embed another
        # note's ID (a plan is `PLAN-FEAT-0006`, a change may be
        # `CHG-20260525-FEAT-0009-Chrome-Polish`) and must not count as rival
        # claims on FEAT-0006/FEAT-0009.
        fm_id = str((fm or {}).get("id", "") or "").strip().strip("\"'")
        claimed = set()
        if fm_id in ids:
            claimed.add(fm_id)
        if m:
            claimed.add("%s-%s" % (m.group(1), m.group(2)))
        for i in claimed:
            claimants.setdefault(i, [])
            if path not in claimants[i]:
                claimants[i].append(path)
    return index, claimants


def validate_unregistered_notes(root, items, note_index, claimants, allowed_status, report):
    """Duplicate-ID detection, plus a frontmatter status check over every note.

    Snapshot retention is deliberately active-and-recent: completed work is
    pruned from SNAPSHOT.yaml and the note becomes the archive. Every other
    check here resolves an item's status *through* the snapshot, so a note that
    is not registered is never inspected at all — drift accumulates in it
    unseen. Being unregistered is normal and is NOT reported; what is reported
    is the drift that used to hide there.
    """
    registered = set()
    for coll in items.values():
        if isinstance(coll, dict):
            registered.update(coll.keys())

    for the_id in sorted(claimants):
        paths = claimants[the_id]
        if len(paths) > 1:
            rels = ", ".join(p.relative_to(root).as_posix() for p in paths)
            report.error(
                "NOTE-DUP-ID",
                "%s is declared by %d notes (%s); IDs must be unique — bare-ID links and lookups "
                "resolve to whichever is indexed first, so the others are silently unreachable"
                % (the_id, len(paths), rels),
            )

    # Every note's *frontmatter* status is checked, registered or not.
    #
    # This used to skip anything in SNAPSHOT.yaml, on the stated grounds that
    # registered notes were "covered by STATUS-VALUE / ITEM-STATUS against the
    # snapshot entry". They were not: STATUS-VALUE reads the *snapshot's* status,
    # so a registered note whose frontmatter held an illegal value passed
    # whenever its snapshot entry held a legal one, and ITEM-STATUS only fires
    # when the two differ in a way the comparison catches. The reported count was
    # a floor, not a census (ISS-0009).
    for the_id, (path, fm) in sorted(note_index.items()):
        nt = note_type(fm)
        status = str((fm or {}).get("status", "") or "").strip()
        if not status or nt not in allowed_status:
            continue
        if status not in allowed_status[nt]:
            where = "" if the_id in registered else "; the note is not in SNAPSHOT.yaml, so no snapshot-driven check covers it"
            report.error(
                "NOTE-STATUS",
                "%s status '%s' not allowed for %s (%s)%s" % (
                    the_id, status, nt, path.relative_to(root).as_posix(), where),
            )


#: Placeholder markers the templates ship. A brief still carrying one has been
#: adopted and then abandoned, which is a different (and more actionable) state
#: than a project that never adopted the convention at all.
_BRIEF_PLACEHOLDER_RE = re.compile(r"REPLACE[ _-]?ME", re.IGNORECASE)


def validate_decision_options(root, report):
    """DECISION-OPTIONS — a decision's options can be read, or nobody can pick one.

    Reported 2026-08-12 on a `proposed` ADR listing three options: there was no
    way to select one. Required since: documents are formatted so that the
    decision can be recorded.

    A control can only offer what a document declares. Measured that day across
    one corpus: three decisions carried an ``## Options`` section in **two**
    different forms, because nothing had ever said which was right — and a form
    the tool cannot read is a decision nobody can record an answer to.

    Both observed forms are legal; what is checked is that the section can be
    read **at all**:

        1. **Label.** rationale…
        ### 1. Label

    An **error**, not a dated warning, and that is ADR-0011 applied rather than
    ignored: the convention is new, so there is no fleet debt to grandfather,
    and a check with nothing to migrate has no reason to warn first.
    """
    decisions_dir = root / "docs" / "decisions"
    if not decisions_dir.is_dir():
        return
    for path in sorted(decisions_dir.glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        body = text
        if not re.search(r"(?m)^##\s+Options\s*$", body):
            continue
        options = _parse_decision_options(body)
        rel = path.relative_to(root).as_posix()
        if len(options) < 2:
            report.error(
                "DECISION-OPTIONS",
                "%s has an `## Options` section that yields %d readable option(s); "
                "a decision offering options must state each as `N. **Label.** …` "
                "or `### N. Label` so the surface can offer them (%s)"
                % (path.stem.split("-")[0] + "-" + path.stem.split("-")[1],
                   len(options), rel),
            )
            continue
        numbers = [o[0] for o in options]
        if numbers != list(range(1, len(numbers) + 1)):
            report.error(
                "DECISION-OPTIONS",
                "%s numbers its options %s; they must run 1..N so a recorded "
                "choice means the same thing to every reader (%s)"
                % (path.stem.split("-")[0] + "-" + path.stem.split("-")[1],
                   numbers, rel),
            )


def _parse_decision_options(text):
    """The validator's own reader — deliberately a second implementation.

    `decisions.py` in the cockpit parses these for the surface. This one exists
    so the *check* does not depend on the tool being installed, which is the
    same reason the validator ships standalone at all.
    """
    out = []
    inside = False
    in_fence = False
    for line in text.splitlines():
        if re.match(r"^\s*(```|~~~)", line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if re.match(r"(?m)^##\s+Options\s*$", line):
            inside = True
            continue
        if inside and re.match(r"^##\s+", line):
            break
        if not inside:
            continue
        stripped = line.strip()
        m = re.match(r"^(\d+)\.\s+\*\*(.+?)\.?\*\*", stripped)
        if m:
            out.append((int(m.group(1)), m.group(2)))
            continue
        m = re.match(r"^###\s+(\d+)\.\s+(.+?)\s*$", stripped)
        if m:
            out.append((int(m.group(1)), m.group(2)))
    return out


#: Matched spans are invisible to readers, so they must be invisible to the
#: check: the ADR template ships the rule-ADR block inside one of these, and a
#: note keeping that comment is not a rule-ADR. Non-greedy; an unterminated
#: `<!--` is malformed markdown and stays visible rather than being guessed at.
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)

#: Only TST IDs are resolved out of `## Conformance` (REQ-0025). Deliberately
#: narrower than ID_RE: the section legally names check codes (DECISION-RULE),
#: type names and prose, and none of those may read as a dangling reference.
_CONFORMANCE_TST_RE = re.compile(r"\bTST-(\d{2,})\b")


def _decision_sections(text):
    """H2 heading -> content lines, for a decision note's visible body.

    Frontmatter, fenced code blocks and HTML comments are removed first: a
    heading inside any of them is quotation, not structure. A `###` heading is
    content of the section above it, not a boundary; an H1 ends the current
    section without starting one. Duplicate headings pool their content.
    """
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4:]
    text = _HTML_COMMENT_RE.sub("", text)
    sections = {}
    current = None
    in_fence = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            current = m.group(1)
            sections.setdefault(current, [])
            continue
        if re.match(r"^#\s", line):
            current = None
            continue
        if current is not None:
            sections[current].append(line)
    return sections


def validate_decision_rule(root, items, note_index, report):
    """DECISION-RULE — a rule-ADR names its domain and its conformance, or it binds nothing.

    ADR-0023 (project-os-dev): a rule of the form *every member of DOMAIN
    satisfies P* is recorded as an ordinary ADR carrying ``## Rule``,
    ``## Domain`` and ``## Conformance`` — a section convention rather than a
    new note kind (ADR-0022), with the ``## Rule`` heading's presence as the
    marker. This check is that convention's named discharge, and ADR-0022 is
    explicit that a convention without one is a preference.

    Fires when **either** required section is missing or empty (REQ-0025),
    because either omission alone produces a rule that binds nothing: with no
    domain nothing says what the check must range over, and with no
    conformance the rule is unenforced by construction — ISS-0005 measured
    five such rules already living in the fleet as feature-less requirements,
    "already effectively feature-exempt with no mechanism at all". And it
    fires at **any** ADR status: a `proposed` rule binds nothing yet but is
    malformed in exactly the same way, and a check that waited for `accepted`
    would let every rule enter the corpus unexamined.

    The parsing line, drawn deliberately (PLAN.md open question 2): only
    ``TST-####`` tokens in ``## Conformance`` are resolved, and a dangling one
    is an error. A validator check code (``DECISION-RULE``, ``REQ-BOXES``), a
    type name ("the enum makes it unrepresentable") and plain prose are all
    legal conformance and are never treated as references. A TST is
    deliberately NOT required: a type that makes the violation unrepresentable
    is the *strongest* discharge in ADR-0023's list, and demanding a test note
    would push authors toward the weaker instrument (the ADR-0010 inversion).
    Headings inside fenced code blocks and HTML comments do not count — the
    ADR template ships the block commented, and the raw template must not arm
    the check against its own output.

    An **error from day one**, chosen against a counted violation set rather
    than inherited (ADR-0011). Censused 2026-08-12 at landing: grep for
    ``^## Rule`` over ``docs/decisions/*.md`` across all 12 repos under
    ~/Dev/repos found exactly two notes carrying the heading — your-health
    ADR-0020 and ADR-0021, the pilot pair — both with non-empty Domain and
    Conformance and resolving TST references (TST-0018, TST-0019), plus one
    non-hit (your-trainer ADR-0009's ``### Rules``, an H3 that is not the
    marker). Zero violations means nothing to migrate, so per ADR-0021's
    precedent a warning would be the permanent tier ADR-0011 forbids. No
    PROMOTIONS entry and no GRANDFATHERED.yaml entries exist for this gate,
    deliberately. The known cost, accepted in ADR-0023's consequences: a note
    using ``## Rule`` casually, as prose scaffolding, is checked as a rule-ADR
    and fails — that is the price of a section convention doing a type's job.
    """
    decisions_dir = root / "docs" / "decisions"
    if not decisions_dir.is_dir():
        return

    def resolves(ref_id):
        if ref_id in note_index:
            return True
        for coll in (items.values() if isinstance(items, dict) else []):
            if isinstance(coll, dict) and ref_id in coll:
                return True
        return False

    for path in sorted(decisions_dir.glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        sections = _decision_sections(text)
        if "Rule" not in sections:
            continue
        rel = path.relative_to(root).as_posix()
        m = ID_RE.match(path.name)
        label = "%s-%s" % (m.group(1), m.group(2)) if m else rel
        for name, why in (
            ("Domain", "a rule that does not name the set it ranges over cannot be conformed to"),
            ("Conformance", "a rule with no named discharge is unenforced by construction"),
        ):
            lines = sections.get(name)
            if lines is None:
                report.error(
                    "DECISION-RULE",
                    "%s carries `## Rule` but no `## %s` section; %s "
                    "(tools/instructions/DECISIONS.md, \"A decision that states "
                    "a rule\") (%s)" % (label, name, why, rel),
                )
            elif not any(l.strip() for l in lines):
                report.error(
                    "DECISION-RULE",
                    "%s carries `## Rule` but its `## %s` section is empty; %s "
                    "(tools/instructions/DECISIONS.md, \"A decision that states "
                    "a rule\") (%s)" % (label, name, why, rel),
                )
        conformance = sections.get("Conformance") or []
        for tm in sorted(set(_CONFORMANCE_TST_RE.findall("\n".join(conformance)))):
            tst_id = "TST-%s" % tm
            if not resolves(tst_id):
                report.error(
                    "DECISION-RULE",
                    "%s `## Conformance` names %s, which resolves to no snapshot "
                    "item or note; a rule discharged by a test that does not "
                    "exist is not discharged (%s)" % (label, tst_id, rel),
                )


def validate_base_status_filters(root, report):
    """Every status literal in a shipped Obsidian view is a status that exists.

    The defect this catches shipped for seven weeks and nobody saw it, because
    a Bases view that matches nothing looks the same as a project with nothing
    in flight: PHASE-0002 renamed the feature statuses `in-progress` and
    `in-review` to `doing` and `review`, and `NAVIGATION.base` kept filtering on
    the old names, so "Features (Open)" was empty in every repo in the fleet.

    Mechanised under ADR-0026 because the drift sweep kept rediscovering this
    class and a check can state it exactly: the filters hold quoted literals in
    a known position, and the allowed set is the same one `load_allowed_status`
    already reads out of STATUSES.md. Union across all types -- a view spans
    types, so a value legal for any note type is legal here.
    """
    bases = root / "docs" / "__bases__"
    if not bases.is_dir():
        return
    allowed = load_allowed_status(root)
    every = set()
    for values in allowed.values():
        every |= set(values)
    if not every:
        return
    for path in sorted(bases.glob("*.base")):
        rel = path.relative_to(root)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if "status" not in line:
                continue
            # `status.containsAny("a", "b")` and `status != "a"` / `status == "a"`
            literals = []
            m = re.search(r"status(?:\.\w+)?\.containsAny\(([^)]*)\)", line)
            if m:
                literals += re.findall(r'"([\w-]+)"', m.group(1))
            m = re.search(r"status\s*[!=]=\s*\"([\w-]+)\"", line)
            if m:
                literals.append(m.group(1))
            unknown = [v for v in literals if v not in every]
            if unknown:
                report.error(
                    "BASE-STATUS",
                    "%s:%d filters on %s, which %s does not allow for any note type; "
                    "a view filtering on a status that does not exist silently matches "
                    "nothing (ADR-0026)"
                    % (rel, lineno, ", ".join("`%s`" % u for u in unknown),
                       "tools/instructions/STATUSES.md"),
                )


def validate_brief(root, report):
    """BRIEF-PLACEHOLDER — the project says what it is, or says nothing.

    ``LLM_BRIEF.md`` ships in every project-os repo describing itself as "the
    machine-oriented project brief". Measured across the fleet on 2026-07-28:
    **10 of 11 repos still carried ``Name: REPLACE ME``**, including the
    template itself and a repo with 43 features. The single exception had been
    created the previous day.

    That file was not failing because nobody needed it. It was failing because
    nothing ever showed it and nothing ever checked it — this validator
    reported dangling links, drifted statuses and unresolved assets, and never
    once noticed that eleven projects had not said what they are.

    A **warning, deliberately**. Erroring would turn ten of eleven repos red
    the moment it landed, and a gate that fails the whole fleet on day one
    teaches people to disable the gate. It escalates when the fleet is filled
    in — the dated-promotion shape ADR-0011 uses.

    A missing brief is **silent**: not every repo adopts the convention, and
    demanding one from a project that never had it is noise rather than a
    finding.
    """
    brief = root / "LLM_BRIEF.md"
    if not brief.is_file():
        return
    try:
        text = brief.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    hits = _BRIEF_PLACEHOLDER_RE.findall(text)
    if hits:
        report.warn(
            "BRIEF-PLACEHOLDER",
            "LLM_BRIEF.md still carries %d template placeholder(s); the brief "
            "is what an agent reads to learn what this project IS, and an "
            "unfilled one teaches it nothing (LLM_BRIEF.md)" % len(hits),
        )


def validate_review_and_issue_fields(note_index, grandfathered, report):
    """REVIEW-ROUND, ISSUE-REPORTER and ISSUE-QUESTION (ADR-0047).

    REVIEW-ROUND: a gate runs at most two rounds (QUALITY.md), so a recorded
    round is 1 or 2, for reviews dated on or after REVIEW_ROUND_FROM. It is an
    error from the start because it reads only reviews made under the cap.

    ISSUE-REPORTER: an open issue created on or after ISSUE_RULES_FROM names
    who reported it, as `user:<name>`, `review` or `agent`, so a reader can
    tell the owner's issues from the ones agents filed.

    ISSUE-QUESTION: such an issue that says it waits on the owner carries a
    `question:` with the question, its options and a recommendation. Measured
    2026-09-18: 16 open issues in your-trainer said they waited on the owner,
    and most did not state a question the owner could answer.
    """
    seen = set()
    for note_id, (path, fm) in sorted(note_index.items()):
        if path in seen or not isinstance(fm, dict):
            continue
        seen.add(path)
        rnd = fm.get("review_round")
        reviewed = str(fm.get("review_date", "") or "").strip().strip("\"'")
        if has_value(rnd) and reviewed >= REVIEW_ROUND_FROM and str(rnd).strip().strip("\"'") not in ("1", "2"):
            report.error("REVIEW-ROUND", "%s records review_round %r; a gate runs at most two rounds, so it is 1 or 2 "
                         "(QUALITY.md, ADR-0028)" % (note_id, rnd))
        if note_type(fm) != "issue":
            continue
        status = str(fm.get("status", "") or "").strip().strip("\"'")
        created = str(fm.get("created", "") or "").strip().strip("\"'")
        if status not in OPEN_ISSUE_STATUSES or not created or created < ISSUE_RULES_FROM:
            continue
        reporter = str(fm.get("reported_by", "") or "").strip().strip("\"'")
        if not REPORTED_BY_RE.match(reporter):
            promotion_emit(report, "ISSUE-REPORTER", grandfathered, note_id)(
                "ISSUE-REPORTER", "%s has no valid `reported_by:` (user:<name>, review or agent; got %r). "
                "Becomes an error on %s (ADR-0047)" % (note_id, reporter, PROMOTIONS["ISSUE-REPORTER"]))
        if has_value(fm.get("question")):
            continue
        owner = str(fm.get("owner", "") or "")
        name = owner.split(":", 1)[1].strip() if owner.startswith("user:") else ""
        waits = r"\b(owner|user)'?s (call|decision|input)\b|\bwaits? on (the )?(owner|user)\b|\bneeds? (the )?(owner|user)'?s? (input|decision)\b"
        if name:
            waits += r"|\b%s'?s (call|decision|input|choice)\b|\b(ask|awaiting|needs?|waits? on) %s\b" % ((re.escape(name),) * 2)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        # The body only: the issue template's own comment on `question:`
        # says "only when it waits on the owner", so reading the frontmatter
        # warned on every new issue made from the template (FEAT-0035 review).
        body = text.split("\n---", 1)[1] if text.startswith("---") and "\n---" in text else text
        if re.search(waits, body, re.I):
            promotion_emit(report, "ISSUE-QUESTION", grandfathered, note_id)(
                "ISSUE-QUESTION", "%s says it waits on the owner but has no `question:`. State the question, the "
                "options and a recommendation, or decide it. Becomes an error on %s (ADR-0047)"
                % (note_id, PROMOTIONS["ISSUE-QUESTION"]))


def validate_release_contents(note_index, report):
    """RELEASE-FEATURES — a release must name features that exist, by the name
    they actually have.

    **A release note's `features:` is the record of what shipped, and nothing
    read it.** Three mutants planted in that field on `your-trainer` all passed
    a clean validator run, so a task closing with *"validate-docs.sh passes, so
    every backfilled wikilink resolves to a real note"* had confirmed nothing.

    Two distinct defects, and they are NOT equally severe — measured rather than
    assumed, because the first draft of this rule repeated a severity it had not
    tested:

    * **An unresolvable id** (`[[FEAT-9999]]`) is load-bearing. `shipped` in the
      cockpit's `unreleased_payload` is built from this field, so the feature is
      silently unreleased forever and re-enters every future release's contents.
    * **A wrong slug on a real id** (`[[FEAT-0085-BleHardening]]` where the note
      is `FEAT-0085-BleReliabilityLayer`) is **not**. Every consumer extracts the
      id by regex and the slug is display, so the tooling is unaffected —
      verified by running `unreleased_payload` both ways and getting the same
      answer. What it breaks is the **Obsidian link**, which resolves by
      filename: a human reader clicks it and lands nowhere.

    Both are errors here because the corpus is clean, not because they weigh the
    same. Across the twelve snapshot-bearing repos: 13 release notes, 87 feature
    refs, **zero** unresolvable ids and **zero** wrong slugs. A rule that fires
    nowhere on arrival costs no repo a red build ([[ADR-0011]] asks for that
    count before a rule lands, not after).

    **What this rule does NOT catch, and a reader should not assume it does:** a
    release naming a feature that resolves perfectly but did not ship in it —
    the mutant that pointed a released v2.1.5 note at a `doing` feature belonging
    to a later unreleased version. That is a semantic claim about history and
    needs a different check; saying so here is cheaper than a reader trusting
    this one to cover it.
    """
    for note_id, (path, fm) in sorted(note_index.items()):
        fm = fm or {}
        if note_type(fm) != "release":
            continue
        for raw in (fm.get("features") or []):
            targets = re.findall(r"\[\[([^\]]+)\]\]", str(raw)) or [str(raw).strip()]
            for target in targets:
                m = re.match(r"(FEAT-\d+)", target)
                if not m:
                    continue
                fid = m.group(1)
                if fid not in note_index:
                    report.error(
                        "RELEASE-FEATURES",
                        "%s names %s in features:, which resolves to no note (%s); "
                        "the unreleased set is built from this field, so a dangling "
                        "id makes that feature unreleased forever" % (note_id, fid, path))
                    continue
                if target == fid:
                    continue
                target_path, target_fm = note_index[fid]
                known = {target_path.stem}
                known.update(str(a).strip() for a in ((target_fm or {}).get("aliases") or []))
                if target not in known:
                    report.error(
                        "RELEASE-FEATURES",
                        "%s names [[%s]] in features:, but %s is %s (%s); the id "
                        "resolves so the tooling is unaffected, and the Obsidian "
                        "link is broken -- a reader clicking it lands nowhere"
                        % (note_id, target, fid, target_path.stem, path))


#: Image suffixes a design may show. A note that embeds one of these HAS
#: something to look at, which is what DESIGN-ASSET is really asking.
DESIGN_IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif")

#: A Markdown image (``![alt](path)``) or an Obsidian embed (``![[path]]``).
#: Both are checked because both are normal: an agent writes the first, and
#: Obsidian writes the second when a person pastes a picture into a note.
DESIGN_IMAGE_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)[^)]*\)|!\[\[([^\]|#]+)")


def design_shows_something(path):
    """True when a design note embeds at least one picture in its body.

    Read as text rather than rendered: this script is the fleet's gate and
    must not depend on a Markdown library. The suffix test is the whole of
    it — a reference to `plate-3.png` is a picture whether or not the file
    resolves, and whether the file EXISTS is a different question from
    whether the design shows anything, deliberately not conflated here.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:                                     # pragma: no cover
        return False
    body = text.split("\n---\n", 2)[-1] if text.startswith("---") else text
    for match in DESIGN_IMAGE_RE.finditer(body):
        target = (match.group(1) or match.group(2) or "").strip().lower()
        if target.split("?")[0].split("#")[0].endswith(DESIGN_IMAGE_SUFFIXES):
            return True
    return False


def validate_design_notes(root, docs_dir, report):
    """DESIGN-ASSET — a design past ``draft`` must have something to look at.

    A design note is a claim about something a person can look at. **That used
    to mean an HTML artifact and now it usually means pictures in the note.**

    *Amended 2026-09-12 (project-os-cockpit REQ-0065, ADR-0043).* This check
    required ``asset:`` on every design past ``draft``, which made the normal
    case fail: most designs are screenshots or mockups, and the honest place
    for those is Markdown images in the note itself. Requiring an HTML file
    taught authors to produce one — measured before the change, ``your-health``
    DES-0002 was a 4.6 MB page carrying 51 base64 PNGs, because an artifact
    could not reference an image file beside it.

    So the rule is the one the check always meant: **something to look at**,
    which is an ``asset:`` *or* an image embedded in the note. A design with
    neither, past ``draft``, is still an error — that is the case the check
    exists for, a note offered for review with nothing to review.

    A declared ``asset:`` must still resolve to a file. That is a dangling
    link and stays an error.

    The orphan direction is a warning and now counts anything the note
    references, not only ``asset:``: once pages and pictures live beside
    notes, an HTML file a note merely links to is claimed as surely as one it
    declares. What remains reportable is a file no note mentions at all —
    a leftover from a rename, which is what this direction was for.
    """
    designs_dir = docs_dir / "designs"
    if not designs_dir.is_dir():
        return

    claimed = set()
    for note_path in sorted(designs_dir.rglob("*.md")):
        fm = parse_frontmatter(note_path) or {}
        if note_type(fm) != "design":
            continue
        rel = note_path.relative_to(root)
        asset = str(fm.get("asset", "") or "").strip()
        the_id = str(fm.get("id", "") or "").strip() or rel.name
        status = str(fm.get("status", "") or "").strip().lower()
        if not asset:
            # `draft` is exempt, and the check's own wording is why: "nothing to
            # review" is only true once something is offered for review. A design
            # note is often written before its artifact exists -- this note's
            # first real use was exactly that -- and forcing an empty placeholder
            # file to satisfy a check is how a gate teaches people to fake it.
            #
            # Pictures in the note are the OTHER way to have something to look
            # at, and since 2026-09-12 they are the normal way.
            if status != "draft" and not design_shows_something(note_path):
                report.error("DESIGN-ASSET", "%s is '%s' and shows nothing: it declares no asset: and embeds no image; a design offered for review needs something to look at, which is pictures in the note or an HTML page in asset: (draft is exempt) (%s)" % (the_id, status or "unset", rel))
            continue
        target = (note_path.parent / asset).resolve()
        if not target.is_file():
            report.error("DESIGN-ASSET", "%s asset: '%s' does not resolve to a file beside the note (%s)" % (the_id, asset, rel))
            continue
        claimed.add(target)

    # A note that merely LINKS a page claims it too. Before markdown-first,
    # `asset:` was the only way to point at a page and this set was built from
    # it alone; now a note may link one the way it links anything else, and
    # reporting that as an orphan would report the new normal.
    for note_path in sorted(designs_dir.rglob("*.md")):
        fm = parse_frontmatter(note_path) or {}
        if note_type(fm) != "design":
            continue
        try:
            text = note_path.read_text(encoding="utf-8")
        except OSError:                                 # pragma: no cover
            continue
        for ref in re.findall(r"\(([^)\s]+\.html)[^)]*\)|\[\[([^\]|#]+\.html)", text):
            target = (ref[0] or ref[1]).strip()
            claimed.add((note_path.parent / target).resolve())

    for artifact in sorted(designs_dir.rglob("*.html")):
        if artifact.resolve() not in claimed:
            report.warn("DESIGN-ORPHAN", "%s is claimed by no design note -- not by an asset:, and not by a link in any note's body; it is either an unwritten design or a leftover from a rename" % artifact.relative_to(root))


def validate_plan_notes(root, docs_dir, allowed_status, grandfathered, report):
    """PLAN-STATE / PLAN-ID — the plan checks STATUSES.md already promises.

    Plans are the one note type found by ``type:`` rather than by ID. They
    deliberately carry no ``id:``: ``PLAN-FEAT-0012`` *contains*
    ``FEAT-0012``, so ``extract_ids`` would let the plan squat its own
    feature's entry in the note index and answer lookups meant for the
    feature. STATUSES.md states that exemption and names this check as what
    covers plans instead — but the check was never written, so the exemption
    silently meant *no* check reached them: ``note_index`` is keyed by ID, and
    the per-note status walk skips a missing status outright. The measurable
    result, before this landed: 19 of 33 plans in project-os-cockpit carried
    no status at all, and three carried the forbidden ID, with the build
    green throughout.

    Three rules, in the order they matter:

    * **PLAN-ID** — a plan must not declare ``id:``. Error immediately: the
      population is tiny (three notes fleet-wide when this shipped, all
      fixed in the same change), and the failure mode it prevents is a
      silently wrong lookup rather than untidy metadata.
    * **PLAN-STATE** — a plan must carry a status drawn from its allowed
      set. Dated promotion (ADR-0011 clause 2) because the existing debt is
      real and clause 3 forbids promoting over it.
    * **PLAN-FOLLOWS** — a plan's status should track its parent feature's,
      which is what STATUSES.md means by "follows its parent feature ...
      advanced at close-out". Always a warning: the mapping is a convention
      with legitimate exceptions (a superseded delivery sequence under a live
      feature is the obvious one), and close-out is what reconciles it.
    """
    if not docs_dir.is_dir():
        return

    # Feature status -> plan status: PLAN_FOLLOWS_FEATURE, module-level and
    # checked by validate_status_tables. It was a local keyed on the retired
    # `in-progress`/`in-review` (ISS-0011), which silently disabled PLAN-FOLLOWS
    # for every actively-built feature.
    follows = PLAN_FOLLOWS_FEATURE

    allowed = allowed_status.get("plan") or set()
    for path in sorted(docs_dir.rglob("*.md")):
        if "__templates__" in path.parts or "__bases__" in path.parts:
            continue
        fm = parse_frontmatter(path)
        if not isinstance(fm, dict) or note_type(fm) != "plan":
            continue
        rel = path.relative_to(root).as_posix()
        label = rel

        declared_id = str(fm.get("id", "") or "").strip().strip("\"'")
        if declared_id:
            report.error(
                "PLAN-ID",
                "%s declares id: %s — plans must not carry an ID. "
                "`extract_ids` reads %s out of it, so the plan can claim its "
                "own feature's entry in the note index and answer lookups "
                "meant for the feature (tools/instructions/STATUSES.md, "
                "`[[plan]]`). Remove `id:` and `aliases:`; plans are found by "
                "type." % (label, declared_id, declared_id.split("-", 1)[-1]),
            )

        status = str(fm.get("status", "") or "").strip()
        emit = promotion_emit(report, "PLAN-STATE", grandfathered, rel)
        if not status:
            emit(
                "PLAN-STATE",
                "%s has no status — plans take one of %s and it is advanced at "
                "close-out (STATUSES.md, `[[plan]]`). Nothing else validates a "
                "plan's status: they are exempt from the ID-keyed checks."
                % (label, ", ".join(sorted(allowed)) or "the plan vocabulary"),
            )
            continue
        if allowed and status not in allowed:
            emit(
                "PLAN-STATE",
                "%s status '%s' not allowed for plan (allowed: %s)"
                % (label, status, ", ".join(sorted(allowed))),
            )
            continue

        # Does it track the feature it implements?
        parent_ids = set()
        for key in ("implements", "parent"):
            parent_ids.update(extract_ids(fm.get(key)))
        for parent_id in sorted(parent_ids):
            entry = NOTE_INDEX_FOR_PLANS.get(parent_id)
            if not entry:
                continue
            parent_fm = entry[1]
            if note_type(parent_fm) != "feature":
                continue
            parent_status = str(parent_fm.get("status", "") or "").strip()
            expected = follows.get(parent_status)
            if expected and status not in expected:
                report.warn(
                    "PLAN-FOLLOWS",
                    "%s is '%s' but %s is '%s' — a plan's status follows its "
                    "feature (expected %s). Close-out advances it; amend the "
                    "plan or the feature if the divergence is deliberate."
                    % (label, status, parent_id, parent_status,
                       " or ".join(sorted(expected))),
                )
            break

    # A PLAN.md that never became a note. It is not a contract violation —
    # plans are found by `type:`, so an untyped file simply is not one — but
    # it is the other half of why plans drift: 19 such files sat under
    # feature `plan/` directories in project-os-cockpit, invisible to every
    # check here and to every cockpit surface, while reading exactly like
    # the 14 that were notes. Warn so the choice is deliberate.
    for path in sorted(docs_dir.rglob("PLAN.md")):
        if "__templates__" in path.parts or "__bases__" in path.parts:
            continue
        fm = parse_frontmatter(path)
        if isinstance(fm, dict) and note_type(fm) == "plan":
            continue
        report.warn(
            "PLAN-UNTYPED",
            "%s has no `type: \"[[plan]]\"` frontmatter, so it is not a plan "
            "note: no status check reaches it, it cannot be linked by ID, and "
            "it never appears in the cockpit. Add plan frontmatter (see "
            "docs/__templates__/plan.md) or rename the file if it is prose."
            % path.relative_to(root).as_posix(),
        )


#: Ported from project-os-cockpit on 2026-09-18 (project-os-dev FEAT-0037,
#: TASK-0136): the acceptance-ledger checks (its ADR-0037) and the frontmatter
#: parse check (its ISS-0214; this repo's ISS-0053). Every repo that keeps
#: ledgers already reads them through release-test.py, so the rules belong here.
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_real_date(raw):
    """A date, not a date-SHAPED string.

    `2026-13-45` matched the regex and was accepted. A ledger is sorted by this
    field, so a nonsense date does not merely look wrong — it reorders which
    verdict wins. Found by independent review, 2026-08-19.
    """
    if not DATE_RE.match(raw or ""):
        return False
    try:
        datetime.date.fromisoformat(raw)
    except ValueError:
        return False
    return True


LEDGERS_REL = "releases/ledgers"
#: The acceptance ledger's outcome vocabulary (project-os-cockpit ADR-0037).
#: Restated here rather than imported: this script is template-owned and runs
#: in twelve repos, none of which may depend on the cockpit being installed.
#: `tests/test_ledger.py::test_taxonomy_documents_exactly_the_vocabulary`
#: keeps the restatement honest by reading TAXONOMY.md against the module.
LEDGER_MARKS = ("pass", "partial", "na", "excused", "blocked", "fail",
                "question")
LEDGER_NEEDS_REASON = tuple(m for m in LEDGER_MARKS if m != "pass")
#: How a result arrived. `ride` is a result an app recorded while a person
#: rode the release test, imported by `release-test.py --import-ride`; it
#: carries the `build` it was earned on (project-os-dev ISS-0109).
LEDGER_METHODS = ("manual", "automated", "migration", "ride")


def _entry_result(entry):
    """A ledger entry's result: `result`, or `mark` in an entry written before it.

    New entries write `result` (project-os-dev ADR-0050). Sealed ledgers are
    records and are never rewritten, so every reader accepts `mark` for good.
    `release-test.py`'s `entry_result` is the same rule.
    """
    value = entry.get("result")
    if value in (None, ""):
        value = entry.get("mark")
    return str(value or "").strip()
LEDGER_NAME_RE = re.compile(r"^(?:WORKING|[A-Z]{2,6}-\d{3,4})-(.+)$")


#: The seven fields ADR-0037 moved into the ledger. Refused **only in a repo
#: that keeps ledgers** — the discriminator matters more than the list: a
#: schema change that broke every repo which had not migrated yet would be a
#: worse failure than the one it fixes, and eight of twelve fleet repos are in
#: exactly that state. Same construction that keeps `mark_check` alive.
LEDGER_MOVED_FIELDS = ("mark", "verdict_date", "verdict_reason",
                       "invalidated_by", "automation", "covered_by",
                       "evidence",
                       # ISS-0224: a position in a document that no longer
                       # exists. Order is (tier, id); grouping is `area`.
                       "section", "ordinal",
                       # ISS-0233: provenance of migrations that are finished.
                       # `migrated_from` names a document nobody can open;
                       # `merged_from` an id space that is gone; `burden` was
                       # empty on every check in the fleet. Git holds the
                       # first two, with the shas ADR-0030 and ADR-0031 name.
                       "migrated_from", "merged_from", "burden")


def validate_vouched_ledgers(root, report, note_index):
    """Every ledger a release vouches for still hashes to what it recorded.

    **Driven from the release note, not from the ledger.** The first version
    read `docs/releases/ledgers/*.json` and checked the ones whose `sealed`
    key was set -- gating the check on a field *inside the file it protects*.
    Independent review reproduced four clean bypasses: delete the `sealed`
    key and rewrite every entry; delete the file; move it out of the
    directory; rewrite LF to CRLF. The record that vouches lives outside the
    file, so the check starts there.

    **Bytes, not text.** `Path.read_text()` normalises newlines, so a CRLF
    rewrite hashed identically -- a hash that is not a hash of the bytes is
    not a hash.
    """
    for note_id, (path, fm) in sorted((note_index or {}).items()):
        if not isinstance(fm, dict):
            continue
        for row in fm.get("ledgers") or []:
            if not isinstance(row, dict) or not row.get("file"):
                continue
            name = str(row["file"])
            vouched = str(row.get("sha") or "")
            target = root / "docs" / LEDGERS_REL / name
            rel = "docs/%s/%s" % (LEDGERS_REL, name)
            if not target.is_file():
                promotion_emit(report, "LEDGER-SEALED", {}, None, key="%s: %s" % (note_id, rel))(
                    "LEDGER-SEALED",
                    "%s vouches for %s and it is not there. A release that "
                    "records what it was measured against, against a file "
                    "nobody can open, is the answer `was release R tested?` "
                    "silently becoming unavailable" % (note_id, rel))
                continue
            raw = target.read_bytes()
            found = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
            if found != vouched:
                promotion_emit(report, "LEDGER-SEALED", {}, None, key="%s: %s" % (note_id, rel))(
                    "LEDGER-SEALED",
                    "%s no longer hashes to what %s records (%s != %s). "
                    "`was release R tested?` is answerable only while that "
                    "answer cannot change"
                    % (rel, note_id, found[:12], vouched[:12] or "nothing"))


def validate_acceptance_location(root, report, note_index):
    """A manual acceptance check lives under docs/tests/acceptance/ (project-os-dev ISS-0063).

    The cockpit reads acceptance checks from that folder only, while release-test.py
    reads every `level: acceptance` note, so a manual check stored beside its
    feature was on the sheet and missing from the cockpit. An automated check
    (one with a `command:`) is run by a machine, and may stay beside its feature.
    Measured before adding this: 666 manual checks in four repos, none outside.
    """
    home = root / "docs" / "tests" / "acceptance"
    for nid, (path, fm) in sorted(note_index.items()):
        fm = fm or {}
        if str(fm.get("level", "") or "").strip().lower() != "acceptance":
            continue
        # A check with `hand_steps:` keeps steps a person runs, so it lives
        # where the release test and the cockpit look, command or not (ISS-0108).
        if str(fm.get("command", "") or "").strip() and not fm.get("hand_steps"):
            continue
        if str(fm.get("id", "") or "").strip() not in ("", nid):
            continue   # a composite name indexed under another id
        try:
            path.relative_to(home)
        except ValueError:
            report.error("ACCEPT-LOCATION", "%s is an acceptance check a person tests by hand, but it is not under "
                         "docs/tests/acceptance/, where the release test and the cockpit look for it; move it there, "
                         "or give it a command: if it is automated (%s)" % (nid, path.relative_to(root)))


def declared_check_kind(fm):
    """The test kind an acceptance check declares in `kind:`, lower-cased, or "".

    project-os-dev ISS-0104 (your-trainer ISS-0414, decided 2026-09-27): a check
    may say `kind: feature` or `kind: regression`, and that wins over the kind
    its `covers:` would give. A `command:` still makes it automated. Read here
    so the validator and `release-test.py` agree on one spelling.
    """
    return str((fm or {}).get("kind", "") or "").strip().lower()


def validate_check_kind(root, report, note_index):
    """A declared `kind:` on an acceptance check is `feature` or `regression`,
    and never sits beside a `command:` (project-os-dev ISS-0104).

    A `command:` decides the kind outright: a machine runs the check, so it is
    an automated test whatever else it says. A `kind:` beside it would be a
    second answer that nothing reads, and a reader who trusted it would be
    wrong. Any other value is refused, because a misspelt `kind: feture` would
    otherwise fall back to the derivation without a word.
    """
    for nid, (path, fm) in sorted(note_index.items()):
        fm = fm or {}
        if note_type(fm) != "test":
            continue
        if str(fm.get("level", "") or "").strip().lower() != "acceptance":
            continue
        if str(fm.get("id", "") or "").strip() not in ("", nid):
            continue   # a composite name indexed under another id
        declared = declared_check_kind(fm)
        if not declared:
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:                           # pragma: no cover
            rel = str(path)
        if str(fm.get("command", "") or "").strip():
            report.error("CHECK-KIND", "%s declares kind: %s and has a command:. A command: makes a check an "
                         "automated test whatever else it says, so remove kind: (TESTING.md, \"The three test "
                         "kinds\") (%s)" % (nid, declared, rel))
        elif declared not in ("feature", "regression"):
            report.error("CHECK-KIND", "%s declares kind: %s; a check's kind is feature or regression, or "
                         "leave kind: out and it is worked out from covers: (TESTING.md, \"The three test "
                         "kinds\") (%s)" % (nid, declared, rel))


_STEP_ITEM_RE = re.compile(r"^ {0,3}\d+[.)]\s+")
_FENCE_LINE_RE = re.compile(r"^\s*(```|~~~)")


def _numbered_step_count(path):
    """How many numbered items the note's `## Steps` holds, by position.

    The count `release-test.py`'s `numbered_steps` makes: a fenced block is an
    example and is skipped, and the section ends at the next heading of its
    level or higher.
    """
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return 0
    if text.startswith("---"):
        end = text.find("\n---", 3)
        text = text[end + 4:] if end != -1 else text
    # `## Steps`, or `## Procedure` when the note has no `## Steps`: the older
    # heading `release-test.py` also reads (project-os-dev TASK-0207).
    for name in ("steps", "procedure"):
        count, depth, inside, fence, found = 0, 0, False, False, False
        for line in text.splitlines():
            if _FENCE_LINE_RE.match(line):
                fence = not fence
                continue
            if fence:
                continue
            heading = re.match(r"^(#{1,6})\s+(.*?)\s*$", line)
            if heading:
                if inside and len(heading.group(1)) <= depth:
                    break
                if not inside and heading.group(2).strip().lower().rstrip(":") == name:
                    inside, depth, found = True, len(heading.group(1)), True
                continue
            if inside and _STEP_ITEM_RE.match(line):
                count += 1
        if found:
            return count
    return 0


def validate_check_commands(root, report, note_index):
    """`commands:` and `hand_steps:` on an acceptance check (project-os-dev ISS-0108).

    `commands:` maps a ledger platform to the command that tests the check
    there, so a test written for one platform takes the check off that
    platform's release test only. `hand_steps:` lists the steps under
    `## Steps` a person still runs where a command covers the check. Both are
    read by `release-test.py`, which keeps a check owed whole when either is
    malformed; this says why (CHECK-COMMANDS).
    """
    ledger_dir = root / "docs" / LEDGERS_REL
    known = sorted({m.group(1) for p in ledger_dir.glob("*.json")
                    for m in [LEDGER_NAME_RE.match(p.stem)] if m}) if ledger_dir.is_dir() else []
    for nid, (path, fm) in sorted(note_index.items()):
        fm = fm or {}
        if note_type(fm) != "test":
            continue
        if str(fm.get("level", "") or "").strip().lower() != "acceptance":
            continue
        if str(fm.get("id", "") or "").strip() not in ("", nid):
            continue   # a composite name indexed under another id
        commands, hand = fm.get("commands"), fm.get("hand_steps")
        if commands in (None, "") and hand is None:
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:                           # pragma: no cover
            rel = str(path)
        command = str(fm.get("command", "") or "").strip()
        if commands not in (None, ""):
            if not isinstance(commands, dict) or not commands:
                report.error("CHECK-COMMANDS", "%s: `commands:` must map platforms to the command that tests the "
                             "check there, such as `commands: {android: \"make test\"}` (%s)" % (nid, rel))
                commands = {}
            for platform, value in sorted(commands.items(), key=lambda kv: str(kv[0])):
                if not isinstance(value, str) or not value.strip():
                    report.error("CHECK-COMMANDS", "%s: `commands.%s` is empty; give it the command that tests the "
                                 "check on %s, or remove the entry (%s)" % (nid, platform, platform, rel))
                if known and platform not in known:
                    report.error("CHECK-COMMANDS", "%s: `commands:` names platform %s, and this repo keeps ledgers "
                                 "only for %s (%s)" % (nid, platform, ", ".join(known), rel))
            if command:
                report.error("CHECK-COMMANDS", "%s has both `command:` and `commands:`. `command:` already covers "
                             "every platform, so keep one of them (%s)" % (nid, rel))
        if hand is None:
            continue
        if not command and not commands:
            report.error("CHECK-COMMANDS", "%s lists `hand_steps:` and has no `command:` or `commands:`. Hand "
                         "steps are the steps a person runs where a command covers the check; without a "
                         "command every step is run by hand (%s)" % (nid, rel))
        if (not isinstance(hand, list) or not hand
                or any(isinstance(n, bool) or not isinstance(n, int) for n in hand)):
            report.error("CHECK-COMMANDS", "%s: `hand_steps:` must be a non-empty list of step numbers, such as "
                         "`hand_steps: [3, 5]` (%s)" % (nid, rel))
            continue
        steps = _numbered_step_count(path)
        for number in sorted(set(hand)):
            if not 1 <= number <= steps:
                report.error("CHECK-COMMANDS", "%s: `hand_steps:` names step %d, and its `## Steps` has %s (%s)"
                             % (nid, number, "no numbered steps" if not steps else "steps 1 to %d" % steps, rel))


#: The walk was renamed the release test (project-os-dev ADR-0050). Each old
#: path, and the name that replaced it. A consumer's own files move with the
#: migration command; the template's copies are deleted by the sync.
RELEASE_TEST_MIGRATE = "python3 tools/scripts/migrate-release-test-names.py --apply"
RELEASE_TEST_OLD_OWN = (
    ("docs/tests/acceptance/WALK.md", "docs/tests/acceptance/RELEASE-TEST.md"),
    ("docs/tests/acceptance/walk", "docs/tests/acceptance/release-test"),
)
RELEASE_TEST_OLD_TEMPLATE = (
    ("tools/scripts/walk-sheet.py", "tools/scripts/release-test.py"),
    ("tools/scripts/walk-tags.py", "tools/scripts/release-test-tags.py"),
    ("tools/scripts/test-walk-sheet.sh", "tools/scripts/test-release-test.sh"),
    ("tools/scripts/test-walk-preparation.py", "tools/scripts/test-release-test-preparation.py"),
    ("docs/__templates__/walk.md", "docs/__templates__/release-test.md"),
    ("tools/skills/walk-procedure", "tools/skills/release-test-procedure"),
    (".claude/skills/walk-procedure", ".claude/skills/release-test-procedure"),
    (".agents/skills/walk-procedure", ".agents/skills/release-test-procedure"),
)


def validate_release_test_names(root, report, note_index):
    """An old name of the release test is an error that names the new one.

    project-os-dev ADR-0050 renamed the walk to the release test in one go,
    with no second period in which both names work. A consumer's files are
    moved by the migration command, and anything the migration missed is
    refused here rather than silently ignored: `release-test.py` reads only the
    new names, so an old one would drop a section or a readiness notice
    without a word.
    """
    for old, new in RELEASE_TEST_OLD_OWN:
        if (root / old).exists():
            report.error("OLD-NAME", "%s is the old name; it is now %s. Run `%s` "
                         "(project-os-dev ADR-0050)" % (old, new, RELEASE_TEST_MIGRATE))
    for old, new in RELEASE_TEST_OLD_TEMPLATE:
        if (root / old).exists():
            report.error("OLD-NAME", "%s is the old name; the template now ships %s. "
                         "Delete it: a template sync deletes it, and nothing reads it "
                         "any more (project-os-dev ADR-0050)" % (old, new))
    procedures = root / "docs" / "tests" / "acceptance" / "release-test"
    for path in sorted(procedures.glob("*.md")) if procedures.is_dir() else []:
        fm = parse_frontmatter(path)
        if isinstance(fm, dict) and "sitting" in fm:
            report.error("OLD-NAME", "%s: `sitting:` is the old name; it is now "
                         "`section:`. Run `%s` (project-os-dev ADR-0050)"
                         % (path.relative_to(root).as_posix(), RELEASE_TEST_MIGRATE))
    for note_id, (path, fm) in sorted((note_index or {}).items()):
        if isinstance(fm, dict) and "walk_readiness_for" in fm:
            report.error("OLD-NAME", "%s: `walk_readiness_for:` is the old name; it is "
                         "now `readiness_for:`. Run `%s` (project-os-dev ADR-0050) (%s)"
                         % (note_id, RELEASE_TEST_MIGRATE, path.relative_to(root).as_posix()))
    claude = root / "CLAUDE.md"
    try:
        text = claude.read_text(encoding="utf-8") if claude.is_file() else ""
    except OSError:
        text = ""
    if "tools/skills/walk-procedure/" in text:
        report.error("OLD-NAME", "CLAUDE.md lists tools/skills/walk-procedure/, the old "
                     "name of tools/skills/release-test-procedure/. Run `%s` "
                     "(project-os-dev ADR-0050)" % RELEASE_TEST_MIGRATE)


def validate_moved_verdict_fields(root, report, note_index):
    """A verdict field on a note, in a repo whose verdicts live in ledgers.

    Two sources for one fact is what this whole decision removes, and the
    stale one wins by being older: `apply_ledger` reads the ledger, so a
    leftover `mark: done` is invisible until somebody greps for it and
    concludes the migration did not run.
    """
    if not (root / "docs" / LEDGERS_REL).is_dir():
        return
    if not any((root / "docs" / LEDGERS_REL).glob("*.json")):
        return
    for note_id, (path, fm) in sorted(note_index.items()):
        if not isinstance(fm, dict):
            continue
        if str(fm.get("level", "") or "").strip().lower() != "acceptance":
            continue
        found = [f for f in LEDGER_MOVED_FIELDS if f in fm]
        if found:
            try:
                rel = path.relative_to(root)
            except ValueError:                       # pragma: no cover
                rel = path
            promotion_emit(report, "LEDGER-FIELD", {}, None,
                           key=["%s: %s" % (note_id, f) for f in found])(
                "LEDGER-FIELD",
                "%s carries %s — this repo records verdicts in "
                "docs/%s/, and a verdict on the note is a second source for "
                "one fact (ADR-0037) (%s)"
                % (note_id, ", ".join("`%s`" % f for f in found),
                   LEDGERS_REL, rel))


def _edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def validate_frontmatter_typos(root, report):
    """A misspelt link field (project-os-dev ISS-0053, TASK-0163).

    `related:` typed as `elated:` parses cleanly, so NOTE-FRONTMATTER cannot
    see it, and the note silently loses its whole link graph. Reported: a
    top-level key that no template or SCHEMAS.md defines and that is one
    letter (two, for a key of six letters or more) from a field that carries
    links. A singular or plural of the field is not a typo.

    Narrow on purpose. Measured over 8,668 notes in the fleet on 2026-09-25:
    flagging every unknown key near ANY known key gave about 50 findings,
    nearly all legitimate project fields (`feature`, `review_note`,
    `decisions`); this rule gives 0, and still catches `elated:`. So it ships
    as an error.
    """
    templates = root / "docs" / "__templates__"
    docs = root / "docs"
    if not templates.is_dir() or not docs.is_dir():
        return
    key_re = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):", re.M)
    known = set()
    for tpl in templates.glob("*.md"):
        text = tpl.read_text(encoding="utf-8", errors="replace")
        if text.startswith("---"):
            known |= set(key_re.findall(text.split("---", 2)[1]))
    schemas = templates / "SCHEMAS.md"
    if schemas.is_file():
        known |= set(re.findall(r"`([a-z_]+):?`", schemas.read_text(encoding="utf-8", errors="replace")))
    links = set(RELATIONSHIP_FIELDS) | {"related"}
    resembles = {}

    def top_keys(path):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):             # pragma: no cover
            return []
        if not text.startswith("---"):
            return []
        return key_re.findall(text.split("\n---", 1)[0])

    for path in sorted(docs.rglob("*.md")):
        if templates in path.parents:
            continue
        for key in cached_note_value(path, "top-keys", top_keys):
            if key in known or key in links or len(key) < 4:
                continue
            if key not in resembles:
                resembles[key] = next((field for field in sorted(links)
                                       if key + "s" != field and field + "s" != key
                                       and 0 < _edit_distance(key, field) <= (1 if len(field) < 6 else 2)), "")
            field = resembles[key]
            if field:
                report.error("FRONTMATTER-TYPO", "%s: frontmatter key `%s:` is defined nowhere and looks like "
                             "`%s:`, a field that carries links; as written, the note has no `%s`"
                             % (path.relative_to(root), key, field, field))


#: Which file indexes which directory (project-os-dev ISS-0052, TASK-0164).
#: (index, directory, "file" for *.md files or "dir" for subdirectories).
#: A CLAUDE.md counts only once it already lists entries of that directory:
#: the check keeps an index complete, it does not demand one.
INDEX_COVERAGE = (
    ("tools/instructions/README.md", "tools/instructions", "file"),
    ("docs/INDEX.md", "tools/instructions", "file"),
    ("tools/skills/README.md", "tools/skills", "dir"),
    ("CLAUDE.md", "tools/instructions", "file"),
    ("CLAUDE.md", "tools/skills", "dir"),
)


def validate_index_coverage(root, grandfathered, report):
    """An index that lists fewer entries than its directory holds.

    Eight instances across two drift sweeps (ISS-0052): docs/INDEX.md without
    TESTING.md and OBSIDIAN.md, tools/skills/README.md without two skills, a
    CLAUDE.md without two more. adapter-sync made checking this a manual step,
    which is the sign it should not be manual.
    """
    for index_rel, dir_rel, kind in INDEX_COVERAGE:
        index, directory = root / index_rel, root / dir_rel
        if not index.is_file() or not directory.is_dir():
            continue
        text = index.read_text(encoding="utf-8", errors="replace")
        if kind == "file":
            entries = sorted(p.name for p in directory.glob("*.md") if p.name != "README.md")
        else:
            entries = sorted(p.name for p in directory.iterdir()
                             if p.is_dir() and not p.name.startswith((".", "_")))
        if index_rel == "CLAUDE.md" and dir_rel + "/" not in text:
            continue
        missing = [e for e in entries if e not in text]
        if missing:
            promotion_emit(report, "INDEX-COVERAGE", grandfathered, index_rel,
                           key=["%s: %s" % (index_rel, e) for e in missing])(
                "INDEX-COVERAGE", "%s lists %d of the %d entries in %s/; missing: %s"
                % (index_rel, len(entries) - len(missing), len(entries), dir_rel, ", ".join(missing)))


def frontmatter_fields_read():
    """Every frontmatter key this validator reads, derived from its own source.

    project-os-dev ISS-0052 (TASK-0165). Walks this file's syntax tree:
    `.get("key")` and `["key"]` on a variable whose name ends in `fm`, and
    every string in a constant or table whose name ends in `_FIELDS` or holds
    "field" (`RELATIONSHIP_FIELDS`, the `back_fields` table that reads
    `fixes:`). Derived, so a check added tomorrow is covered without a list
    to remember.
    """
    import ast
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    keys = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "get" and node.args
                and isinstance(node.func.value, ast.Name) and node.func.value.id.endswith("fm")
                and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            keys.add(node.args[0].value)
        elif (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
                and node.value.id.endswith("fm") and isinstance(node.slice, ast.Constant)
                and isinstance(node.slice.value, str)):
            keys.add(node.slice.value)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and (target.id.endswith("_FIELDS") or "field" in target.id.lower()):
                    keys |= {n.value for n in ast.walk(node.value)
                             if isinstance(n, ast.Constant) and isinstance(n.value, str)
                             and re.fullmatch(r"[a-z_]+", n.value)}
    return keys


def validate_fields_documented(root, grandfathered, report):
    """A frontmatter field the validator enforces that no document defines.

    Pass 12 of the drift sweep found `waiver_expires:` (an error when missing,
    documented nowhere) and `fixes:` (drives PARENT-BACKLINK, absent from the
    schema). A reader who follows SCHEMAS.md should never trip a check it
    never mentioned (ISS-0052).
    """
    schemas = root / "docs" / "__templates__" / "SCHEMAS.md"
    if not schemas.is_file():
        return
    text = schemas.read_text(encoding="utf-8", errors="replace")
    documented = set(re.findall(r"`([a-z_]+)`", text)) | set(re.findall(r"`([a-z_]+):", text))
    for key in sorted(frontmatter_fields_read() - documented):
        promotion_emit(report, "FIELD-UNDOCUMENTED", grandfathered, key)(
            "FIELD-UNDOCUMENTED", "the validator reads frontmatter field `%s:`, and "
            "docs/__templates__/SCHEMAS.md does not define it" % key)


#: Files a citation may name before the repo has them, each with its reason.
_OPTIONAL_CITATIONS = frozenset({
    "GRANDFATHERED.yaml",   # written the first time a repo grandfathers a finding
    # A person's own Claude Code settings: on their machine, ignored by git,
    # never in a clone. HOOKS.md names it, so the check passed on the author's
    # Mac and failed in CI (project-os-dev TASK-0232).
    "settings.local.json",
})
_CITED_PATH_RE = re.compile(r"`([A-Za-z0-9_.][A-Za-z0-9_./-]*/[A-Za-z0-9_./-]*\.(?:md|py|sh|yaml|yml|json|mjs|base))`")
_CITED_SECTION_RE = re.compile(r"`([A-Za-z0-9_.][A-Za-z0-9_./-]*\.md)`,?\s+\"([^\"]+)\"")
_CITATION_PLACEHOLDER_RE = re.compile(r"YYYY|0000|0001|\.\.\.|Short-|[<>*{}]|####")


def validate_citations(root, grandfathered, report):
    """A cited path or section that resolves nowhere (project-os-dev ISS-0052, TASK-0166).

    Twenty-two instances over two drift sweeps: paths that resolve nowhere and
    section headings that do not exist. Read: the startup files, every
    instruction and every skill. A backticked path with a folder in it is
    resolved against the citing file's folder, the repo root, the adapter and
    agent folders and the templates. Skipped: placeholders, a path whose first
    folder exists in none of those (it is relative to something the sentence
    names, like `plan/PLAN.md`), anything that lands in `docs/` outside the
    templates (a project's own content, which a template may cite before a
    project has it), and `_OPTIONAL_CITATIONS`. A cited section,
    `` `FILE.md`, "Heading" ``, must match a heading or a bold lead-in of that
    file, backticks ignored. Quoted sentences and bare `ADR-####` ids are left
    alone: the first is prose, the second is CONTEXT.md's citation rule.
    """
    files = [root / name for name in ("AGENTS.md", "CONTEXT.md", "CLAUDE.md")]
    files += sorted((root / "tools" / "instructions").glob("*.md"))
    files += sorted((root / "tools" / "skills").glob("*/SKILL.md"))
    docs, templates = (root / "docs").resolve(), (root / "docs" / "__templates__").resolve()

    def bases(src):
        return [src.parent, root, root / "docs", root / "tools" / "adapters" / "claude-code",
                root / "tools" / "adapters" / "codex", root / "tools" / "agents", templates]

    def norm(text):
        return re.sub(r"[`*]", "", text).strip().rstrip(".:").lower()

    anchor_cache = {}

    def anchors(path):
        if path not in anchor_cache:
            found = []
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("#"):
                    found.append(norm(re.sub(r"^#+\s*", "", line)))
                found += [norm(m) for m in re.findall(r"\*\*([^*]+)\*\*", line)]
            anchor_cache[path] = found
        return anchor_cache[path]

    for src in files:
        if not src.is_file():
            continue
        fence = False
        for number, line in enumerate(src.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if line.strip().startswith("```"):
                fence = not fence
                continue
            if fence:
                continue
            where = "%s:%d" % (src.relative_to(root), number)
            for match in _CITED_PATH_RE.finditer(line):
                ref = match.group(1)
                if _CITATION_PLACEHOLDER_RE.search(ref) or Path(ref).name in _OPTIONAL_CITATIONS:
                    continue
                # Runtime state the scripts write while they run, never committed
                # (TEST-RUNS.md; project-os-dev FEAT-0042).
                if ref.startswith(".project-os/"):
                    continue
                first = ref.split("/")[0]
                #: Only the bases the path can start from: where its first
                #: folder exists, or the citing folder for a `..` path.
                starts = [src.parent] if first in ("..", ".") else [b for b in bases(src) if (b / first).is_dir()]
                if not starts:
                    continue
                hit = next(((b / ref).resolve() for b in starts if (b / ref).exists()), None)
                if hit is None:
                    tried = [(b / ref).resolve() for b in starts]
                    if all(docs in t.parents and templates not in t.parents for t in tried):
                        continue
                    # Keyed without the line number, which moves with any edit above it.
                    promotion_emit(report, "CITATION", grandfathered, where,
                                   key="%s: %s" % (src.relative_to(root), ref))(
                        "CITATION", "%s cites `%s`, which resolves to no file" % (where, ref))
            for match in _CITED_SECTION_RE.finditer(line):
                ref, heading = match.group(1), match.group(2)
                target = next(((b / ref) for b in bases(src) if (b / ref).is_file()), None)
                if target is None and (root / "tools" / "instructions" / Path(ref).name).is_file():
                    target = root / "tools" / "instructions" / Path(ref).name
                if target is None:
                    continue
                wanted = norm(heading)
                if not any(a == wanted or a.startswith(wanted) for a in anchors(target)):
                    promotion_emit(report, "CITATION", grandfathered, where,
                                   key="%s: %s#%s" % (src.relative_to(root), ref, heading))(
                        "CITATION", '%s cites `%s`, "%s", and that file has no such heading'
                        % (where, ref, heading))


def validate_frontmatter_parses(root, report):
    """A note whose frontmatter is not YAML ([[ISS-0214]]).

    Identity comes from the FILENAME almost everywhere, so a note whose
    frontmatter will not parse still indexes, still links, still counts -- and
    every field on it silently reads as absent. No status, no parent, no
    phase. It is worse than a wrong value and it fired twice in one day:
    `TASK-0521` shipped with unescaped quotes in its title, and `FEAT-0128`
    with a truncated `tasks:` list, both past a green validator.
    """
    try:
        import yaml
    except ImportError:                                  # pragma: no cover
        return
    docs = root / "docs"
    if not docs.is_dir():
        return
    def yaml_error(path):
        """"" when the frontmatter parses as YAML (or there is none), else
        the parser's first line. Cached by path, size and mtime (ISS-0093)."""
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:                                  # pragma: no cover
            return ""
        if not text.startswith("---"):
            return ""
        if frontmatter_is_strict_yaml(path):
            return ""                    # PyYAML already parsed this text
        try:
            #: **A real YAML parse, not `load_yaml`.** This script's own
            #: parser is a deliberate dependency-free SUBSET, and it is
            #: lenient exactly where a broken note is broken -- it read
            #: `title: "Retire "old" from it"` without complaint. So the
            #: check needs PyYAML, and is silent where PyYAML is absent
            #: rather than pretending a subset parse is a YAML parse.
            yaml.load(text.split("---", 2)[1], Loader=_yaml_loader())
        except Exception as exc:                         # noqa: BLE001
            return str(exc).splitlines()[0] or type(exc).__name__
        return ""

    for path in sorted(docs.rglob("*.md")):
        error = cached_note_value(path, "yaml-error", yaml_error)
        if error:
            try:
                rel = path.relative_to(root)
            except ValueError:                           # pragma: no cover
                rel = path
            promotion_emit(report, "NOTE-FRONTMATTER", {}, None, key=str(rel))(
                "NOTE-FRONTMATTER",
                "%s: frontmatter does not parse (%s). Identity comes from the "
                "filename, so this note still indexes and links while every "
                "field on it reads as absent" % (rel, error))


def _blob_sha(text):
    """Git's blob hash, computed rather than shelled out."""
    import hashlib

    raw = text.encode("utf-8")
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def _sealed_shas(note_index):
    """`{ledger filename: sha}` from every release note's `ledgers:`."""
    out = {}
    for _note_id, (_path, fm) in (note_index or {}).items():
        if not isinstance(fm, dict):
            continue
        for row in fm.get("ledgers") or []:
            if isinstance(row, dict) and row.get("file"):
                out[str(row["file"])] = str(row.get("sha") or "")
    return out


def validate_ledgers(root, report, note_index):
    """The acceptance ledgers — required fields, reasons, and immutability.

    Three rules, and the third is the one that makes *"was release R tested?"*
    answerable at all:

    * every entry names a check, a date, an author and a method;
    * every mark but `pass` carries a reason — [[ADR-0029]]'s rule, enforced
      here for the first time against something that exists (`verdict_reason:`
      was non-empty on **0 of 671** notes, because nobody ever wrote one of the
      marks that demanded it);
    * **a sealed ledger differing from its committed content is an error.**
      Without that, the ledger is a mutable log, which is a scalar with extra
      steps.

    A repo with no ledger directory is silent: nine of twelve fleet repos have
    none, and absent is a real state rather than a broken one.
    """
    import json
    import subprocess

    ledger_dir = root / "docs" / LEDGERS_REL
    if not ledger_dir.is_dir():
        return
    sealed_shas = _sealed_shas(note_index)
    for path in sorted(ledger_dir.glob("*.json")):
        rel = "docs/%s/%s" % (LEDGERS_REL, path.name)
        # A filename the reader cannot place is a ledger that disappears from
        # its own platform while it still looks read -- the same
        # failure the `_platform_of` fix closed, reached through a different
        # door (independent review, finding 5).
        if not LEDGER_NAME_RE.match(path.stem):
            report.error(
                "LEDGER-NAME",
                "%s does not name a platform. It must be "
                "`WORKING-<platform>.json` or `REL-####-<platform>.json`, or "
                "its verdicts are invisible to every query" % rel)
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            report.error("LEDGER-PARSE", "%s is not readable as JSON: %s"
                         % (rel, exc))
            continue
        if not isinstance(data, dict):
            report.error("LEDGER-PARSE", "%s is not an object" % rel)
            continue
        stated = str(data.get("platform") or "").strip()
        named = LEDGER_NAME_RE.match(path.stem)
        if stated and named and stated != named.group(1):
            report.error(
                "LEDGER-NAME",
                "%s says platform %r and is filed under %r. The reader "
                "REFUSES this rather than guessing, so one such file makes "
                "every ledger in the repo unreadable"
                % (rel, stated, named.group(1)))
        entries = data.get("entries") or []
        pairs = set()
        for n, entry in enumerate(entries):
            if not isinstance(entry, dict):
                report.error("LEDGER-ENTRY", "%s entry %d is not an object"
                             % (rel, n))
                continue
            check = str(entry.get("check") or "").strip()
            when = str(entry.get("date") or "").strip()
            if not check:
                report.error("LEDGER-ENTRY",
                             "%s entry %d names no check" % (rel, n))
                continue
            pairs.add((check, when))
            if not _is_real_date(when):
                report.error("LEDGER-ENTRY", "%s %s has no usable date (%r)"
                             % (rel, check, when))
            if "platform" in entry:
                report.error(
                    "LEDGER-ENTRY",
                    "%s %s carries its own platform — the platform is the "
                    "ledger's, and an entry that can contradict its file is a "
                    "second encoding of one fact" % (rel, check))
            if note_index and check not in note_index:
                report.error("LEDGER-ENTRY",
                             "%s %s is not a note in this repo" % (rel, check))
            if entry.get("invalidated_by"):
                if _entry_result(entry):
                    report.error(
                        "LEDGER-ENTRY",
                        "%s %s carries both a result and an invalidation — they "
                        "are two events and belong on two lines" % (rel, check))
                continue
            both = [str(entry.get(k) or "").strip() for k in ("result", "mark")]
            if all(both) and both[0] != both[1]:
                report.error(
                    "LEDGER-ENTRY",
                    "%s %s says result %r and mark %r. `mark` is the old name of "
                    "`result` (project-os-dev ADR-0050), so one entry holds two "
                    "answers; keep `result`" % (rel, check, both[0], both[1]))
            mark = _entry_result(entry)
            if mark not in LEDGER_MARKS:
                report.error("LEDGER-MARK", "%s %s has result %r; expected one "
                             "of %s" % (rel, check, mark,
                                        ", ".join(LEDGER_MARKS)))
                continue
            if mark in LEDGER_NEEDS_REASON and not str(
                    entry.get("reason") or "").strip():
                report.error(
                    "LEDGER-REASON",
                    "%s a %s verdict on %s needs a reason — the result and its "
                    "justification are one event, so a check cannot leave the "
                    "gate without saying why" % (rel, mark, check))
            method = str(entry.get("method") or "").strip()
            if method not in LEDGER_METHODS:
                report.error("LEDGER-ENTRY", "%s %s has method %r; expected "
                             "one of %s" % (rel, check, entry.get("method"),
                                            ", ".join(LEDGER_METHODS)))
            # A ride result names the build it was earned on, such as
            # "2.2.0 (123)": the import writes it, and without it nobody can
            # tell which candidate the rider was holding (ISS-0109).
            build = entry.get("build")
            if "build" in entry and (not isinstance(build, str) or not build.strip()):
                report.error("LEDGER-ENTRY", "%s %s has an empty `build`; it names "
                             "the build the result was earned on, such as "
                             "\"2.2.0 (123)\"" % (rel, check))
            elif method == "ride" and "build" not in entry:
                report.error("LEDGER-ENTRY", "%s %s was recorded in a ride and "
                             "names no `build`" % (rel, check))
            if not str(entry.get("by") or "").strip():
                report.error("LEDGER-ENTRY",
                             "%s %s names nobody in `by`" % (rel, check))

        for n, item in enumerate(data.get("evidence") or []):
            if not isinstance(item, dict):
                continue
            key = (str(item.get("check") or "").strip(),
                   str(item.get("date") or "").strip())
            if key not in pairs:
                report.error(
                    "LEDGER-EVIDENCE",
                    "%s evidence %d is for %s @ %s, which matches no entry — "
                    "evidence for a test nobody recorded is a claim with "
                    "nothing behind it" % (rel, n, key[0] or "?", key[1] or "?"))

        if str(data.get("sealed") or "").strip() and path.name not in sealed_shas:
            promotion_emit(report, "LEDGER-SEALED", {}, None, key=str(rel))(
                "LEDGER-SEALED",
                "%s is sealed and no release note vouches for it. A sealed "
                "ledger with nothing recording its hash is exactly the state "
                "the old check could not tell from a good one -- add "
                "`ledgers: [{file, sha}]` to its release" % rel)




#: Fields the tools write into old notes (derive-pointers.py, derive-lists.py).
#: A diff that touches only these is the tooling at work, not an edit.
TOOL_WRITTEN_FIELDS = ("superseded", "superseded_by", "amended_by", "tasks",
                       "features", "issues", "requirements")


def _git_out(root, *args):
    try:
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def release_boundary(root):
    """The git tag of the newest release that is out, or "".

    From the release notes first: a `released` REL-* note says which tag it
    shipped as, which a tag pattern can only guess (release-test.py's
    `last_release` reads them the same way). A repo with no such note falls
    back to the newest tag git can reach from HEAD.
    """
    found = []
    rel = root / "docs" / "releases"
    if rel.is_dir():
        for path in sorted(rel.glob("*.md")):
            fm = parse_frontmatter(path)
            if not isinstance(fm, dict) or note_type(fm) != "release":
                continue
            if str(fm.get("status", "")).strip() != "released":
                continue
            tag = str(fm.get("tag", "") or "").strip()
            if tag:
                found.append((str(fm.get("date", "") or ""), tag))
    if found:
        return sorted(found)[-1][1]
    out = _git_out(root, "describe", "--tags", "--abbrev=0", "HEAD")
    return (out or "").strip()


def _split_note(text):
    """(frontmatter dict, body text) of a note's text."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    fm = load_yaml(text[4:end])
    return (fm if isinstance(fm, dict) else {}), text[end + 4:]


def _only_tool_written(before, after):
    """True when the two versions differ only in what the tools write:
    a supersession or amendment pointer, the `superseded` status that comes
    with it, or a reverse list derive-lists.py keeps."""
    fm_a, body_a = _split_note(before)
    fm_b, body_b = _split_note(after)
    if body_a != body_b:
        return False
    keys = (set(fm_a) | set(fm_b)) - set(TOOL_WRITTEN_FIELDS)
    for key in keys:
        if fm_a.get(key) == fm_b.get(key):
            continue
        if key == "status" and str(fm_b.get(key, "")).strip() == "superseded":
            continue
        return False
    return True


def changed_since_head(root):
    """Repo-relative paths changed since HEAD (staged, unstaged or new), and
    the note ids their file names carry."""
    paths = set()
    for args in (("diff", "--name-only", "HEAD"), ("ls-files", "--others", "--exclude-standard")):
        out = _git_out(root, *args)
        if out:
            paths.update(l.strip() for l in out.splitlines() if l.strip())
    ids = set()
    for rel in paths:
        m = ID_RE.match(Path(rel).name)
        if m:
            ids.add("%s-%s" % (m.group(1), m.group(2)))
    return paths, ids


def _mentions(line, about):
    paths, ids = about
    if any(p in line for p in paths):
        return True
    m = re.match(r"^(?:ERROR|WARN)\s+\[[A-Z0-9-]+\]\s+([A-Z]+-\d+[A-Za-z]?)\b", line)
    return bool(m and m.group(1) in ids)


def release_date(root):
    """(tag, date) of the newest `released` REL note that states a date, or ("", "")."""
    found = []
    rel = root / "docs" / "releases"
    if rel.is_dir():
        for path in sorted(rel.glob("*.md")):
            fm = parse_frontmatter(path)
            if not isinstance(fm, dict) or note_type(fm) != "release":
                continue
            if str(fm.get("status", "")).strip() != "released":
                continue
            date = str(fm.get("date", "") or "").strip()[:10]
            if re.match(r"^\d{4}-\d{2}-\d{2}$", date):
                found.append((date, str(fm.get("tag", "") or fm.get("id", "") or path.stem).strip()))
    if not found:
        return "", ""
    date, tag = sorted(found)[-1]
    return tag, date


def released_finished(root, note_index):
    """(release, ids of notes finished when it went out and finished now).

    From the notes alone when the newest released REL note states its date: a
    note finished now whose `updated:` is on or before that date. That answer
    is the same in every checkout; reading statuses at the git tag, below, is
    not, because a shallow clone (CI's) or an archive carries no tags, and
    there nothing would be hidden (project-os-dev TASK-0186). The git reading
    is the fallback for a repo that tags releases without a release note.
    """
    tag, date = release_date(root)
    if date:
        out = set()
        for nid, (_path, fm) in note_index.items():
            fm = fm or {}
            if str(fm.get("status", "")).strip() not in PHASE_RESOLVED.get(note_type(fm), ()):
                continue
            updated = str(fm.get("updated") or fm.get("created") or "")[:10]
            if re.match(r"^\d{4}-\d{2}-\d{2}$", updated) and updated <= date:
                out.add(nid)
        return tag, out
    return _released_finished_at_tag(root, note_index)


def _released_finished_at_tag(root, note_index):
    """(tag, ids of notes finished when that release went out and finished now).

    project-os-dev TASK-0184, decided 2026-09-26: a note released earlier should
    only be the subject of a finding about a newer note that changes what it
    shipped, and that finding belongs on the newer note. So content rules stop
    judging these notes; structural checks and FROZEN-EDIT still do. Each
    note's status at the tag is read once, in one `git cat-file --batch` call,
    and cached with the note.
    """
    tag = release_boundary(root)
    if not tag or _git_out(root, "rev-parse", "--verify", "--quiet", tag + "^{commit}") is None:
        return "", set()
    kind = "status-at-" + tag
    finished_now, statuses, misses = {}, {}, []
    for nid, (path, fm) in note_index.items():
        ntype = note_type(fm or {})
        if str((fm or {}).get("status", "")).strip() not in PHASE_RESOLVED.get(ntype, ()):
            continue
        finished_now[nid] = (path, ntype)
        try:
            st = path.stat()
        except OSError:
            continue
        key = os.path.abspath(path)
        cache = _cache_for(_cache_file_for(key))
        hit = cache["entries"].get(key + "#" + kind)
        if hit and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
            statuses[nid] = hit[2]
        else:
            misses.append((nid, path, st))
    if misses:
        rels = [p.relative_to(root).as_posix() for _n, p, _s in misses]
        raw = subprocess.run(["git", "cat-file", "--batch"], cwd=root, capture_output=True,
                             input="".join("%s:%s\n" % (tag, r) for r in rels).encode()).stdout
        pos = 0
        for nid, path, st in misses:
            end = raw.index(b"\n", pos)
            header = raw[pos:end].decode(errors="replace").split()
            pos = end + 1
            status = ""
            if len(header) >= 3 and header[1] != "missing":
                size = int(header[2])
                status = str(_split_note(raw[pos:pos + size].decode(errors="replace"))[0].get("status", "") or "").strip()
                pos += size + 1
            statuses[nid] = status
            key = os.path.abspath(path)
            cache = _cache_for(_cache_file_for(key))
            cache["entries"][key + "#" + kind] = [st.st_size, st.st_mtime_ns, status]
            cache["dirty"] = True
    return tag, {nid for nid, (_p, ntype) in finished_now.items()
                 if statuses.get(nid, "") in PHASE_RESOLVED.get(ntype, ())}


def validate_frozen_edits(root, report):
    """FROZEN-EDIT: a released ticket was edited (ISS-0097, ADR-0048).

    A warning, never an error (decided 2026-09-26): editing a frozen ticket must
    stay possible for unforeseen cases. The warning names the ticket, so the edit is a visible choice rather than
    routine upkeep. A pure rename is not an edit: that is how the archive
    moves a note (ISS-0091). Nor is a diff that touches only the fields the
    tools write, such as a supersession pointer.
    """
    #: A ticket is a record of an event, and once the release that shipped it
    #: is out it is frozen: a task or issue finished by then, and every change
    #: note, which is a record from the day it is written. Built from the
    #: registered tables, so a new terminal status needs no second edit here.
    frozen = {"task": PHASE_RESOLVED["task"], "issue": PHASE_RESOLVED["issue"],
              "change": ALLOWED_STATUS["change"]}
    if _git_out(root, "rev-parse", "--git-dir") is None:
        return
    tag = release_boundary(root)
    if not tag or _git_out(root, "rev-parse", "--verify", "--quiet", tag + "^{commit}") is None:
        return
    out = _git_out(root, "diff", "--name-status", "-M", "HEAD", "--", "docs")
    if not out:
        return
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        code, path = parts[0], parts[-1]
        if code.startswith("R100") or code.startswith("A") or code.startswith("D"):
            continue
        # A ticket is a Markdown note. A changed picture under docs/ is bytes,
        # not text, and reading it stopped the validator (project-os-dev TASK-0235).
        if not path.endswith(".md"):
            continue
        before = parts[1]
        old = _git_out(root, "show", "%s:%s" % (tag, before))
        if old is None:
            continue
        fm = _split_note(old)[0]
        ntype = note_type(fm)
        if ntype not in frozen or str(fm.get("status", "")).strip() not in frozen[ntype]:
            continue
        head = _git_out(root, "show", "HEAD:%s" % before)
        try:
            now = (root / path).read_text(encoding="utf-8")
        except OSError:
            continue
        if head is not None and _only_tool_written(head, now):
            continue
        the_id = str(fm.get("id", "") or "").strip() or Path(path).stem
        report.warn("FROZEN-EDIT", "%s was %s when %s was released, so it is a record now; "
                    "this edit changes it. Keep it if it corrects something nobody foresaw, "
                    "otherwise record the new fact in a new note (ADR-0048) (%s)"
                    % (the_id, str(fm.get("status", "")).strip(), tag, path))


def validate(root, report):
    report.old = load_old_findings(root)
    # Self-check first: it needs no repo state, and a validator whose own status
    # tables disagree cannot be trusted to report on anything else.
    validate_status_tables(report)
    validate_frontmatter_parses(root, report)
    validate_frontmatter_typos(root, report)

    snap_path = root / "SNAPSHOT.yaml"
    if not snap_path.is_file():
        report.error("SNAP-MISSING", "SNAPSHOT.yaml not found at repo root")
        return
    try:
        snap = load_snapshot_yaml(snap_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        report.error("SNAP-PARSE", "SNAPSHOT.yaml failed to parse: %s" % str(exc).splitlines()[0])
        return
    if not isinstance(snap, dict):
        report.error("SNAP-PARSE", "SNAPSHOT.yaml did not parse to a mapping")
        return

    for key in ("version", "updated", "counters", "focus", "items"):
        if key not in snap:
            report.error("SNAP-KEYS", "SNAPSHOT.yaml missing required top-level key: %s" % key)

    items = snap.get("items") or {}
    counters = snap.get("counters") or {}
    docs_dir = root / "docs"
    note_index, note_claimants = build_note_index(docs_dir)
    allowed_status = load_allowed_status(root)
    validate_ledgers(root, report, note_index)
    validate_acceptance_location(root, report, note_index)
    validate_check_kind(root, report, note_index)
    validate_check_commands(root, report, note_index)
    validate_release_test_names(root, report, note_index)
    ledger_cleared = _ledger_cleared(root)
    validate_moved_verdict_fields(root, report, note_index)
    validate_vouched_ledgers(root, report, note_index)
    grandfathered = load_grandfathered(root)
    validate_index_coverage(root, grandfathered, report)
    validate_fields_documented(root, grandfathered, report)
    validate_citations(root, grandfathered, report)
    verification_cfg = snap.get("verification") if isinstance(snap.get("verification"), dict) else {}
    try:
        staleness_days = int(verification_cfg.get("staleness_days", DEFAULT_STALENESS_DAYS))
    except (TypeError, ValueError):
        staleness_days = DEFAULT_STALENESS_DAYS

    # -- STATUS-VALUE-NOTE: a status a type does not allow, checked by walking
    #    docs/ rather than any index.
    #
    #    STATUS-VALUE has always run inside the SNAPSHOT items loop, so it only
    #    sees notes the snapshot registers. Measured 2026-08-20: 906 of 1438
    #    typed notes -- 63% -- are unregistered, because retention keeps the
    #    snapshot to active-and-recent. Four illegal statuses sat on disk in
    #    that blind spot, three of them `change` notes at `active`, which
    #    ALLOWED_STATUS has never permitted.
    #
    #    **The first fix for this was itself blind**, and it is worth recording
    #    why. It iterated `note_index`, on the reasoning that the note walk is
    #    where the notes are -- and `build_note_index` holds 1194 entries and
    #    **zero** CHG notes, so the check could not see a single one of the
    #    notes that motivated it. Placing a rule "on the note walk" is not the
    #    same as placing it where its subjects are; this walks the tree.
    #
    #    Same family as FEATURE-UNCOVERED, which read 0 against 88 for exactly
    #    this reason. STATUS-VALUE stays: the snapshot loop also compares the
    #    snapshot's copy of a status against the note's (ITEM-STATUS), which
    #    this cannot do -- it never reads the snapshot.
    for _p in sorted(docs_dir.rglob("*.md")):
        #: Templates and bases carry placeholder frontmatter, and every other
        #: walk in this file skips them (`build_note_index`, and the walks at
        #: the PLAN and TYPE gates). A template's `status:` is an example, not
        #: a claim about the project.
        if "__templates__" in _p.parts or "__bases__" in _p.parts:
            continue
        _fm = parse_frontmatter(_p) or {}
        _nt = note_type(_fm)
        _st = str(_fm.get("status", "") or "").strip()
        if not _nt or not _st:
            continue
        _allowed = allowed_status.get(_nt)
        if _allowed and _st not in _allowed:
            _nid = str(_fm.get("id", "") or "").strip() or _p.name
            promotion_emit(report, "STATUS-VALUE-NOTE", grandfathered, _nid)(
                "STATUS-VALUE-NOTE",
                "%s status '%s' not allowed for %s (allowed: %s) [%s]" % (
                    _nid, _st, _nt, ", ".join(sorted(_allowed)),
                    _p.relative_to(root)))

    def emit_for(gate, item_id):
        """report.warn when `item_id` was already violating `gate` at promotion, else report.error."""
        if item_id in grandfathered.get(gate, ()):
            return report.warn
        return report.error
    report.predates = predates_rule(note_index, root)
    report.archived = {i for i, (p, _fm) in note_index.items()
                       if p.relative_to(root).as_posix().startswith(ARCHIVE_DIR)}
    report.release_tag, report.released = released_finished(root, note_index)
    validate_unregistered_notes(root, items, note_index, note_claimants, allowed_status, report)
    NOTE_INDEX_FOR_PLANS.clear()
    NOTE_INDEX_FOR_PLANS.update(note_index)
    #: **A finished feature that nothing verifies** ([[TASK-0523]], REQ-0051).
    #:
    #: Walked over the NOTES, not the snapshot collections. The first cut sat
    #: in the snapshot loop and fired **zero** times against a measured 88
    #: findings, because retention prunes terminal features out of
    #: `SNAPSHOT.yaml` -- a rule placed exactly where its subjects are not.
    #:
    #: One finding, on the FEATURE, at its terminal status -- not a per-check
    #: obligation and not a badge that counts checks ([[ADR-0027]],
    #: [[ADR-0030]]).
    #:
    #: **A warning, and deliberately undated.** [[ADR-0011]] clause 3 forbids
    #: promoting over debt: **225** terminal features fleet-wide have no
    #: acceptance check under the rule as it SHIPS (`done` alone), **139**
    #: counting only the three repos that hold a suite (2026-08-20). The
    #: totals move under every commit; the **86** in repos with no suite at
    #: all does not, because those nine repos are not changing. A date would either
    #: fail every build on arrival or be moved when it did, and a promotion
    #: nobody intends to honour teaches people to ignore the table.
    #:
    #: **Only where there is something to cover WITH.** Nine of the twelve
    #: fleet repos hold no acceptance suite at all; firing there would scold
    #: them for not using a mechanism they never adopted.
    #:
    #: **The escape is `acceptance_exception:`**, and the rule is dishonest
    #: without it: some features never can have a check -- an engine with no
    #: user-facing surface, a phase of work, a repo that ships prose. Said
    #: once, in the note, at scaffold time when the reason is known.
    if _repo_has_an_acceptance_suite(note_index):
        _covered = _features_covered_by_acceptance(note_index)
        for _fid, (_fpath, _ffm) in sorted(note_index.items()):
            _ffm = _ffm or {}
            if note_type(_ffm) != "feature":
                continue
            if str(_ffm.get("status", "") or "").strip().lower() != TERMINAL.get("features"):
                continue
            if str(_ffm.get("acceptance_exception", "") or "").strip():
                continue
            if _fid in _covered:
                continue
            report.warn(
                "FEATURE-UNCOVERED",
                "%s is done and no acceptance check covers it; add one, or "
                "record why it needs none in `acceptance_exception:`" % _fid)

    validate_base_status_filters(root, report)
    validate_brief(root, report)
    validate_decision_options(root, report)
    validate_decision_rule(root, items, note_index, report)
    validate_design_notes(root, docs_dir, report)
    validate_release_contents(note_index, report)
    validate_review_and_issue_fields(note_index, grandfathered, report)
    validate_owner_words(root, docs_dir, report)
    validate_frozen_edits(root, report)
    validate_plan_notes(root, docs_dir, allowed_status, grandfathered, report)

    def resolves(ref_id):
        for coll in items.values():
            if isinstance(coll, dict) and ref_id in coll:
                return True
        return ref_id in note_index

    # -- per-item checks
    all_snapshot_ids = []
    path_alias_items = []
    # subject id -> the tests naming it in `covers:` (ADR-0032). Built once:
    # the validator has no index of its own -- it works from SNAPSHOT.yaml plus
    # note frontmatter -- so the reverse direction is materialised here rather
    # than looked up per subject.
    covers_index = {}
    for _tst_id, (_tst_path, _tst_fm) in note_index.items():
        if note_type(_tst_fm) != "test":
            continue
        _subjects = extract_ids((_tst_fm or {}).get("covers"))
        # A repo that has not consolidated its fields yet keeps its coverage.
        # These are the FORWARD fields `covers:` renames -- test -> subject, the
        # same direction -- so reading them is a rename transition and not a
        # return to the bidirectional pair ADR-0032 removes. The subject's own
        # `tests:` is deliberately NOT read here.
        #
        # Measured when the inversion landed: without this, obsidian-supernote-
        # sync silently lost its one VERIFY finding, because its TST-0001 says
        # `verifies:` and nothing had rewritten it. A gate that quietly stops
        # firing in a repo nobody is looking at is the worst shape this change
        # could have taken.
        if not _subjects:
            for _legacy in ("features", "verifies", "validates"):
                _subjects = extract_ids((_tst_fm or {}).get(_legacy))
                if _subjects:
                    break
        for _subject in _subjects:
            covers_index.setdefault(_subject, set()).add(_tst_id)
    for coll_name, coll in (items.items() if isinstance(items, dict) else []):
        if not isinstance(coll, dict):
            continue
        expected_types = COLLECTION_TYPE.get(coll_name, set())
        for item_id, entry in coll.items():
            if not isinstance(entry, dict):
                report.error("ITEM-SHAPE", "%s.%s is not a mapping" % (coll_name, item_id))
                continue
            all_snapshot_ids.append(item_id)
            # SNAPSHOT.md specifies `file`; accept `path` as a legacy alias used by some downstream repos.
            file_rel = entry.get("file") or entry.get("path") or ""
            if not entry.get("file") and entry.get("path"):
                path_alias_items.append(item_id)
            fm = {}
            if not file_rel:
                report.error("ITEM-FILE", "%s has no file path in snapshot" % item_id)
            else:
                note_path = root / file_rel
                if not note_path.is_file():
                    report.error("ITEM-FILE", "%s file does not exist: %s" % (item_id, file_rel))
                else:
                    fm = parse_frontmatter(note_path) or {}
                    fm_id_raw = str(fm.get("id", "") or "").strip()
                    fm_ids = extract_ids(fm.get("id", ""))
                    if fm_id_raw != item_id and fm_ids and item_id not in fm_ids:
                        report.error("ITEM-ID", "%s note frontmatter id is %s (%s)" % (item_id, fm.get("id"), file_rel))
                    nt = note_type(fm)
                    if expected_types and nt and nt not in expected_types:
                        report.error("ITEM-TYPE", "%s note type '%s' not in %s (%s)" % (item_id, nt, sorted(expected_types), file_rel))
                    snap_status = entry.get("status", "")
                    fm_status = fm.get("status", "")
                    if snap_status and fm_status and str(snap_status) != str(fm_status):
                        report.error("ITEM-STATUS", "%s status drift: snapshot=%s note=%s (%s)" % (item_id, snap_status, fm_status, file_rel))
            status = str(entry.get("status", ""))
            # A collection may map to several note types -- `decisions` accepts
            # both `adr` and `decision`. Check the union: a status legal for any
            # accepted type is legal. This was `next(iter(expected_types), None)`
            # until ISS-0015, which picked ONE type out of an unordered set, so a
            # bogus status on a decisions-collection item errored or passed by
            # hash seed -- a per-run coin flip rather than a stable check. It
            # reads correct today only because `adr` and `decision` happen to
            # carry the same vocabulary; a repo customising one re-splits them.
            known = [t for t in sorted(expected_types or ()) if t in allowed_status]
            if status and known:
                legal = set()
                for t in known:
                    legal |= allowed_status[t]
                if status not in legal:
                    report.error("STATUS-VALUE", "%s status '%s' not allowed for %s (allowed: %s)" % (
                        item_id, status, "/".join(known), ", ".join(sorted(legal))))

            # -- link integrity
            for field in RELATIONSHIP_FIELDS:
                for ref in extract_ids(entry.get(field)):
                    if not resolves(ref):
                        report.error("LINK", "%s.%s references %s which resolves to no snapshot item or note" % (item_id, field, ref))

            # -- verification invariant
            terminal = TERMINAL.get(coll_name)
            # ADR-0007: requirements are gated on their acceptance criteria
            # (REQ-BOXES), never on linked tests. `verified` was retired
            # precisely because requirement-level test-gating was the wrong
            # instrument; re-applying it here — and only to requirements that
            # happen to link a test — would reintroduce it through the back
            # door and perversely punish linking one at all. Test status stays
            # informational for requirements; VERIFY still gates tasks, issues
            # and features, where linked tests are the agreed instrument.
            if coll_name == "requirements":
                terminal = None
            # A check is verified BY BEING TESTED BY HAND, and its verdict lives in
            # `mark:`. Demanding linked passing tests before it may be
            # retired would gate a human judgement on an automated one --
            # the collision ADR-0030 gives the type its own name to avoid.
            if coll_name == "checks":
                terminal = None
            if terminal and status == terminal:
                waiver = str(fm.get("verification_waiver", "") or entry.get("verification_waiver", "")).strip()
                # ADR-0032: the verification link has ONE encoding and one
                # direction -- the test's `covers:` -- so this reads the reverse
                # index rather than the subject's own list. `tests:` on the
                # subject was the second, hand-maintained copy, and 20 of the
                # fleet's 61 feature->test edges disagreed with it when measured.
                #
                # `tests:` is still unioned in for `task`, `issue` and
                # `requirement`, which are not normalised yet (330 live edges
                # against the feature's 62). A feature's `tests:` is gone from
                # the schema, so for a feature this is the reverse index alone.
                linked_tests = set(covers_index.get(item_id, ()))
                if coll_name != "features":
                    linked_tests |= set(extract_ids(entry.get("tests"))) | set(extract_ids(fm.get("tests")))
                if waiver:
                    expires_raw = fm.get("waiver_expires") or entry.get("waiver_expires")
                    expires = _parse_date(expires_raw)
                    if not has_value(expires_raw):
                        emit_for("WAIVER", item_id)(
                            "WAIVER",
                            "%s is %s under a waiver with no waiver_expires:; an open-ended waiver is a rule "
                            "deletion written in the passive voice (ADR-0010)" % (item_id, terminal))
                    elif expires is None:
                        emit_for("WAIVER", item_id)(
                            "WAIVER", "%s waiver_expires is not a YYYY-MM-DD date: %r" % (item_id, expires_raw))
                    elif expires < _today():
                        # The date passing is the only cause, so it is an
                        # error only in a release check (TASK-0231).
                        dated_emit(report, emit_for("WAIVER", item_id))(
                            "WAIVER", "%s is %s under a waiver that expired %s; renew it with a reason or "
                            "satisfy the gate" % (item_id, terminal, expires))
                    else:
                        report.warn("VERIFY-WAIVED", "%s is %s under recorded waiver (expires %s): %s"
                                    % (item_id, terminal, expires, waiver))
                else:
                    for tst in sorted(linked_tests):
                        # ADR-0031/ADR-0032: an acceptance test rests at
                        # `active` and its verdict is `mark:`, so demanding
                        # `passing` of one would fire on every note in a suite
                        # of several hundred. ADR-0032 removes `tests:` from
                        # the feature, which closes this by construction there;
                        # `task`, `issue` and `requirement` still carry the
                        # field (330 live edges fleet-wide against the
                        # feature's 62), so the guard stays until those are
                        # normalised too. It is deliberately keyed on the
                        # LEVEL and not on the id prefix -- after the merge a
                        # manual check and a pytest module share the `TST-` space.
                        # ADR-0034: an acceptance test gates what it COVERS,
                        # like any other test. What differs is only what
                        # `settled` means -- a runner's exit code for an
                        # executable test, a settled `mark:` for a manual one --
                        # so the gate asks that question instead of demanding a
                        # status the manual population never holds.
                        #
                        # This `continue` was ADR-0031's stopgap: acceptance
                        # tests rest at `active`, and a gate demanding `passing`
                        # would have fired on every note in a suite. Skipping
                        # them was right for a day and is exactly the
                        # special-case ADR-0034 removes.
                        # ADR-0025 (project-os-dev): a test that carries a command: is
                        # settled by CI, which runs it on every push, whatever its
                        # level; the note holds no verdict for this gate to read, so
                        # it asks nothing of it. Checked before the acceptance branch,
                        # because an acceptance check with a command: is automated
                        # (TESTING.md, "When to create", rule 3) and has no mark to
                        # settle. A manual test is still held to `passing` and freshness.
                        # A per-platform `commands:` map counts the same way: CI runs
                        # it on that platform, as `release-test.py` reads it (ISS-0111).
                        tst_commands = _test_commands(note_index[tst][1] or {}) if tst in note_index else []
                        if tst_commands:
                            # ...unless the command names something that no longer
                            # exists (ported from project-os-cockpit's ADR-0038):
                            # a renamed test file leaves a command that runs
                            # nothing, and nothing would say so.
                            if any(resolve_command(c, root) == CMD_BROKEN for c in tst_commands):
                                promotion_emit(report, "VERIFY-COMMAND", grandfathered, item_id,
                                               key="%s: %s" % (item_id, tst))(
                                    "VERIFY-COMMAND",
                                    "%s is %s but linked automated test %s has a broken command -- "
                                    "it names something that no longer exists, so nothing is verifying it"
                                    % (item_id, terminal, tst))
                            continue
                        if _is_acceptance_test(tst, note_index):
                            if not _acceptance_is_settled(tst, note_index, ledger_cleared):
                                promotion_emit(
                                    report, "VERIFY-ACCEPTANCE",
                                    grandfathered, item_id, key="%s: %s" % (item_id, tst))(
                                    "VERIFY-ACCEPTANCE",
                                    ("%s is %s but the acceptance test %s covering it is not "
                                     "settled -- no ledger verdict clears it (pass, partial, na "
                                     "or excused on some platform)"
                                     if ledger_cleared is not None else
                                     "%s is %s but the acceptance test %s covering it is not "
                                     "settled -- its mark is not done/incomplete/canceled")
                                    % (item_id, terminal, tst))
                            continue
                        tst_status = ""
                        tests_coll = items.get("tests") or {}
                        if tst in tests_coll and isinstance(tests_coll[tst], dict):
                            tst_status = str(tests_coll[tst].get("status", ""))
                        elif tst in note_index:
                            tst_status = str((note_index[tst][1] or {}).get("status", ""))
                        else:
                            emit_for("VERIFY", item_id)("VERIFY", "%s is %s but linked test %s was not found" % (item_id, terminal, tst))
                            continue
                        if tst_status != "passing":
                            emit_for("VERIFY", item_id)("VERIFY", "%s is %s but linked test %s is '%s', not passing" % (item_id, terminal, tst, tst_status))
                        elif tst in note_index and is_stale(note_index[tst][1], staleness_days):
                            # REQ-0023: verification that was true a year ago is not
                            # evidence about today's system. Only a date passing makes
                            # a test stale, so it is an error in the release check and
                            # a warning at a commit, a push and in CI (project-os-dev
                            # TASK-0236).
                            dated_emit(report, emit_for("VERIFY", item_id))(
                                "VERIFY", "%s is %s but linked manual test %s is passing yet stale (last_verified over %d days ago)"
                                % (item_id, terminal, tst, staleness_days))
                    if coll_name == "features":
                        for task_ref in extract_ids(entry.get("tasks")):
                            t_entry = (items.get("tasks") or {}).get(task_ref)
                            t_status = str(t_entry.get("status", "")) if isinstance(t_entry, dict) else str((note_index.get(task_ref, (None, {}))[1] or {}).get("status", ""))
                            if t_status and t_status not in RESOLVED_STATUSES:
                                emit_for("VERIFY", item_id)("VERIFY", "%s is done but task %s is '%s', not scope-resolved (%s)" % (item_id, task_ref, t_status, "/".join(RESOLVED_STATUSES)))

            # -- deferral invariants (STATUSES.md "Deferral and re-adoption")
            if coll_name == "features":
                for task_ref in extract_ids(entry.get("tasks")):
                    t_entry = (items.get("tasks") or {}).get(task_ref)
                    t_status = str(t_entry.get("status", "")) if isinstance(t_entry, dict) else str((note_index.get(task_ref, (None, {}))[1] or {}).get("status", ""))
                    if t_status == "deferred":
                        report.error("DEFER-SCOPE", "%s lists deferred task %s in tasks: (its scope); descope it into deferred: per the deferral procedure (tools/skills/status-transition/SKILL.md)" % (item_id, task_ref))
            # a blank snapshot status must not mask a deferred note
            eff_status = status or str(fm.get("status", "") or "")
            if eff_status == "deferred" and coll_name in ("tasks", "issues", "requirements", "features"):
                if not (has_value(entry.get("phase")) or has_value(fm.get("phase"))):
                    report.error("DEFER-HOME", "%s is deferred without a forward home: set phase to a future phase or the PHASE-999 parking lot" % item_id)
                if coll_name == "tasks":
                    if not (has_value(entry.get("origin")) or has_value(fm.get("origin"))):
                        report.error("DEFER-ORIGIN", "%s is deferred without origin provenance (the former parent)" % item_id)
                    if has_value(entry.get("parent")) or has_value(fm.get("parent")):
                        report.error("DEFER-PARENT", "%s is deferred but still has a parent; descoping clears parent (origin + phase replace it while parked)" % item_id)

    # -- every type the CORPUS uses is known to the status tables (ISS-0124)
    #
    # `validate_status_tables` already guards table against table: it errors when
    # an internal table names a type ALLOWED_STATUS lacks. That is one direction.
    # This is the other, and it is the one a real note travels -- nothing asked
    # whether every type appearing in notes has an entry, so a type nobody
    # tabulated had its `status:` read, rendered, coloured and sorted while being
    # validated against nothing.
    #
    # Found downstream: project-os-cockpit's ARCHITECTURE.md read `status: draft`
    # for three months and no gate ever mentioned it, because `architecture` had
    # no table. A typo, a retired value, or a status meaningless for that type
    # would all have passed the same way.
    #
    # A warning, not an error (ADR-0011's shape): a repo that has invented a note
    # type has done nothing wrong, and failing its build on the day this ships
    # would be the ISS-0057 mistake. What it must not do is stay silent.
    # Walks docs/ directly rather than note_index, and that is the whole
    # difficulty. `note_index` is keyed by IDs matching ID_PREFIXES -- ADR, DES,
    # FEAT, ISS, PHASE, REL, REQ, RISK, TASK, TST, WF -- and the notes this check
    # exists for carry none of them: ARCHITECTURE.md is `ARCH`, the glossary is
    # `GLOSSARY`, a directory signpost is `DOCS-README`. An index-based version
    # of this check was written first and reported nothing, because it could not
    # see a single one of its own subjects. The types with no status table are
    # exactly the types with no ID prefix, and for the same reason: nobody
    # tabulated them.
    seen_types = {}
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for path in sorted(docs_dir.rglob("*.md")):
            if "__templates__" in path.parts or "__bases__" in path.parts:
                continue
            fm = parse_frontmatter(path)
            if not isinstance(fm, dict):
                continue
            ntype = note_type(fm)
            rel = path.relative_to(root).as_posix()
            if not ntype:
                continue
            if ntype in STATUS_FREE_TYPES:
                # The exemption must not become a hiding place: a status-free
                # type that quietly acquires a status is back to a value nothing
                # validates, which is the condition this whole check is about.
                if has_value(fm.get("status")):
                    promotion_emit(report, "STATUS-TYPE", grandfathered, rel)(
                        "STATUS-TYPE",
                        "%s is a '%s' note, a type recorded as carrying no lifecycle status, but "
                        "declares status: '%s'; give the type a table or drop the field"
                        % (rel, ntype, str(fm.get("status")).strip('"')))
                continue
            if ntype in ALLOWED_STATUS:
                continue
            seen_types.setdefault(ntype, rel)
    for ntype, rel in sorted(seen_types.items()):
        # Keyed by the type: `rel` is only the first note found with it.
        promotion_emit(report, "STATUS-TYPE", grandfathered, rel, key=ntype)(
            "STATUS-TYPE",
            "note type '%s' appears in docs/ but has no entry in ALLOWED_STATUS and is not in "
            "STATUS_FREE_TYPES, so any status: it carries is validated against nothing (e.g. %s)"
            % (ntype, rel))

    # -- test verification fields (ADR-0010; REQ-0022 / REQ-0023)
    for the_id, (path, fm) in sorted(note_index.items()):
        if note_type(fm) != "test":
            continue
        rel = path.relative_to(root).as_posix()
        command = str((fm or {}).get("command", "") or "").strip()
        status = str((fm or {}).get("status", "") or "").strip()
        level = str((fm or {}).get("level", "") or "").strip().lower()

        # ADR-0031's central construction, asserted rather than trusted. An
        # acceptance test rests at `active`; that is the ONLY reason the
        # review gate, the runner-only rule and the `Run` obligation stay off
        # a population of several hundred self-re-arming rows. One careless
        # status write undoes it, and the symptom -- a badge nobody can act on
        # (ADR-0027) -- appears far from the cause.
        #
        # `command:` is the deliberate exception and the whole point of the
        # merged type: an acceptance test that declares a way to run itself
        # HAS been automated, and the runner owns its status from then on.
        # `ready` is forbidden EVEN WITH a command:, and that exception to the
        # exception is the whole point. `ready` means defined and never
        # executed, and it is the status the `Run` obligation counts -- so an
        # acceptance test parked there with a command: reaches the badge, which
        # is what ADR-0027 forbids for this population.
        #
        # Reproduced by independent review before this line existed: give one
        # migrated note a command: and status: ready and the validator said OK
        # while the badge went 3 -> 4. A bulk automation pass (TASK-0485's
        # shape, 203+ notes) would have walked straight into it.
        #
        # `passing`/`failing` stay exempt with a command: until the COMMAND-VERDICT
        # cutover (ADR-0025: a command: test records no verdict at all); erroring
        # here first would promote that rule over its counted debt.
        forbidden = (ACCEPTANCE_FORBIDDEN_STATUSES if not command
                     else tuple(s for s in ACCEPTANCE_FORBIDDEN_STATUSES
                                if s not in TEST_RUNNER_STATUSES))
        if level == "acceptance" and status in forbidden:
            emit_for("ACCEPTANCE-STATUS", the_id)(
                "ACCEPTANCE-STATUS",
                "%s is at level: acceptance and status: '%s' -- it rests at `active` and its verdict is "
                "`mark:` (ADR-0031). Holding '%s' puts it in front of the review gate and/or the Run "
                "obligation, which is what ADR-0027 forbids for this population. A command: exempts "
                "`passing`/`failing` here until the COMMAND-VERDICT cutover, but never `ready`, which is the status the "
                "Run obligation counts (%s)" % (the_id, status, status, rel))

        #: **A check names what it verifies** (REQ-0060). Without a `FEAT-*` or
        #: an `ISS-*` its test kind cannot be derived and it defaults to a
        #: behaviour claim -- which keeps it on the list, the safe direction,
        #: but by guessing rather than by reading.
        #:
        #: Automated checks are exempt: `command:` decides their test kind
        #: outright, so nothing about them is being guessed.
        if level == "acceptance" and not command:
            refs = extract_ids((fm or {}).get("covers"))
            if not any(r.startswith(("FEAT-", "ISS-")) for r in refs):
                promotion_emit(report, "CHECK-SUBJECT", grandfathered, the_id)(
                    "CHECK-SUBJECT",
                    "%s names no FEAT-* or ISS-* in covers:, so its test kind cannot be derived and it "
                    "defaults to a feature check -- name the feature it verifies, or the issue whose "
                    "fix it verifies (ADR-0039) (%s)" % (the_id, rel))

        #: **What a test needs is one of a few words** (project-os-dev TASK-0218).
        #: The pre-push run skips a note whose `needs:` meet `prepush.skip_needs`,
        #: so a misspelt need ("netwrok") would quietly run a check that was
        #: meant to wait for CI. The values are TAXONOMY.md's `needs` (tests).
        needs = (fm or {}).get("needs")
        if needs not in (None, "", []):
            values = needs if isinstance(needs, list) else [needs]
            unknown = [str(v) for v in values if str(v).strip().lower() not in TEST_NEEDS]
            if unknown:
                report.error(
                    "TEST-NEEDS",
                    "%s has needs: %s, which TAXONOMY.md's `needs` (tests) does not list; allowed: %s (%s)"
                    % (the_id, ", ".join(unknown), ", ".join(TEST_NEEDS), rel))

        if command:
            # ADR-0025 (project-os-dev) replaces ADR-0010 here: a test that carries
            # a command: records no verdict at all. CI runs it and a red run is a
            # red build, so `ready`, `passing`, `failing`, `last_run:` and
            # `exit_code:` on such a note are a verdict written where none belongs.
            # A warning until the PROMOTIONS cutover, because 33 notes carried one
            # the day this landed.
            verdict_fields = [k for k in ("last_run", "exit_code") if has_value((fm or {}).get(k))]
            # An acceptance check at `ready` has already drawn ACCEPTANCE-STATUS,
            # an error, for this status; saying it again as a warning reported one
            # fact twice (project-os-cockpit's tests caught it, ISS-0068).
            status_verdict = ((status in TEST_RUNNER_STATUSES or status == "ready")
                              and not (level == "acceptance" and status == "ready"))
            if status_verdict or verdict_fields:
                promotion_emit(report, "COMMAND-VERDICT", grandfathered, the_id)(
                    "COMMAND-VERDICT",
                    "%s declares a command: and carries a verdict (%s); an executable test records no "
                    "verdict, CI is the verdict (ADR-0025; STATUSES.md [[test]]). Set status: active and "
                    "drop last_run:/exit_code: (%s)" % (
                        the_id, ", ".join((['status: %s' % status] if status_verdict else []) + verdict_fields), rel))
        else:
            # A test the corpus treats as automated but that declares no way to run
            # is a status no machine can refresh. Release verification re-runs a
            # note's `command:` to move a STALE verdict back to CURRENT; with no
            # entrypoint that trip is impossible, so `passing` becomes a claim
            # nobody can check without first reverse-engineering which module
            # verifies it.
            #
            # A warning with a promotion date (PROMOTIONS, 2026-11-12), per
            # ADR-0011: measured across the
            # twelve repos the cockpit renders, 91 of 92 test notes are automated
            # and only one declares a command, so erroring on day one would fail
            # every repo for a rule none of them knew existed.
            if status in TEST_RUNNER_STATUSES and not _declares_manual(fm):
                promotion_emit(report, "TEST-ENTRYPOINT", grandfathered, the_id)(
                    "TEST-ENTRYPOINT",
                    "%s is '%s' and is not declared manual, but has no command:; nothing can re-run it, so its "
                    "status cannot be refreshed by machine -- add a command:, or say kind: manual (%s)"
                    % (the_id, status, rel))
            if not has_value((fm or {}).get("last_verified")):
                if level == "acceptance":
                    # An acceptance test records WHEN IT WAS TESTED in
                    # `verdict_date:`, beside the `mark:` that says what the test
                    # found. Demanding `last_verified:` as well would be the same
                    # fact in two fields, which is the duplication ADR-0032 exists
                    # to remove -- and the migration would have had to synthesise
                    # it, inventing a date for 669 notes.
                    #
                    # Found by RUNNING the migration, not by reading the ADR: the
                    # pilot's 34 notes failed this rule the moment they became
                    # tests, which is a sixth collision ADR-0031 did not name. Its
                    # five were about gates that fire on a STATUS; this one fires
                    # on a FIELD, and no amount of resting at `active` avoids it.
                    #
                    # Staleness for this population is `invalidated_by:` against
                    # `verdict_date:` -- change-driven, not time-driven -- so the
                    # TEST-STALE branch below is deliberately skipped too.
                    continue
                if status == "ready":
                    # `ready` means defined but not yet executed -- STATUSES.md calls
                    # it "the only honest state for a check that has never run".
                    # Demanding a last_verified: date here would force the author to
                    # assert a run that did not happen, which is the assertion problem
                    # ADR-0010 removed. A `ready` test satisfies no verification gate
                    # anyway, so nothing is weakened by letting it say so.
                    #
                    # RESTORED 2026-08-14, and how it was lost is the reason this
                    # comment is long. Added 2026-08-01 by 5a487ad; removed by
                    # 59bd47c three weeks later -- not by decision, but by a
                    # whole-file overwrite from a downstream copy that predated it.
                    # 5a487ad's own message predicted exactly that: the fixes "had
                    # been made downstream and never pushed up, so every sync
                    # reported them as local divergence and they were one --force
                    # away from being lost." They were then lost, and the cost was
                    # paid downstream, where authoring a genuinely never-run manual
                    # test required typing a verification date for a test nobody had
                    # performed, plus a paragraph of prose explaining that the field
                    # did not mean what the field means.
                    continue
                emit_for("TEST-FIELDS", the_id)(
                    "TEST-FIELDS",
                    "%s is a manual test with no last_verified:; record when the procedure was last performed, "
                    "or give it a command: so it can be executed (%s)" % (the_id, rel))
            elif is_stale(fm, staleness_days):
                report.warn(
                    "TEST-STALE",
                    "%s was last verified %s, over %d days ago; it no longer satisfies the verification gate (%s)"
                    % (the_id, str((fm or {}).get("last_verified")).strip('"'), staleness_days, rel))

    # -- SURFACE-ORPHAN: a check names a surface that does not exist (ISS-0250)
    #
    # `surface_coverage()` joins a surface to its checks on the **lower-cased,
    # stripped title**. There is no link, no id and no reverse check, so
    # editing a surface's `title:` moves its count to zero and moves nothing
    # else -- and **the two states render identically**: a surface with
    # genuinely no checks and a surface whose checks were orphaned by a rename
    # both read *"no checks"*. The orphaned one is the more urgent of the two
    # and is the one the surface tells you least about.
    #
    # Measured (ISS-0250, reproduced by independent review): case and
    # SURROUNDING whitespace survive the join; an em dash retyped as a hyphen
    # does not, and **8 of `your-trainer`'s 15** surface titles contain an em
    # dash. `Riding - routes` drops that surface from 91 checks to 0 with no
    # validator error and no test failure.
    #
    # This closes it from the side where the population lives -- `area:` values
    # naming no surface -- because nothing checked them at all. The other
    # direction (a surface no check names) is NOT reported: that is the row
    # FEAT-0130 built the type to produce.
    #
    # **Guarded on "this repo has surfaces".** Eleven of twelve fleet repos
    # hold no `SUR-*` note, and a rule that fires on every check in a repo
    # that never opted into the type is a rule people turn off.
    #
    # **One finding per orphaned NAME, not per check.** A rename orphans every
    # check on the surface at once; 91 identical errors describe one edit.
    #
    # Warned with a promotion date (ADR-0011 clause 3): measured in this repo
    # 2026-08-21, 21 distinct `area:` values over 34 checks name no surface,
    # because only `SUR-0001` was ever written. That is real debt and it is one
    # note per surface to clear -- it is not a reason to ship the rule silent.
    surface_titles = {}
    for the_id, (path, fm) in note_index.items():
        if note_type(fm) != "surface":
            continue
        key = surface_key((fm or {}).get("title"))
        if key:
            surface_titles.setdefault(key, the_id)
    if surface_titles:
        orphans = {}
        for the_id, (path, fm) in sorted(note_index.items()):
            if note_type(fm) != "test":
                continue
            raw_area = str((fm or {}).get("area") or "").strip()
            #: An empty `area:` is the un-placed check, not an orphaned one --
            #: `TST-0015` and `TST-0018` in `your-trainer` are exactly that.
            if not raw_area or surface_key(raw_area) in surface_titles:
                continue
            orphans.setdefault(raw_area, []).append(the_id)
        for raw_area, ids in sorted(orphans.items()):
            promotion_emit(report, "SURFACE-ORPHAN", grandfathered, raw_area)(
                "SURFACE-ORPHAN",
                "%d check(s) name area: %r and no surface carries that title, so their coverage "
                "reads as zero and the surface -- if one was renamed -- is indistinguishable from "
                "one nobody has ever tested; add a SUR-* note with that title, or correct the "
                "area: (e.g. %s)" % (len(ids), raw_area, ", ".join(ids[:3])))

    # -- REVIEW-STALE: a verdict outlives the work it judged (ISS-0253)
    #
    # `review_verdict` is **sticky and nothing refreshes it.** A reviewer
    # writes `changes-requested`, the findings are acted on -- often within the
    # hour -- the note reaches `done`/`merged`/`fixed`/`implemented`, and no
    # mechanism writes a new verdict. Measured against `git archive f5ca55b`:
    # **56 notes carry an owed verdict, 51 of them at a terminal status**, the
    # earliest EIGHT dated 2026-07-30.
    #
    # *(ISS-0253 filed 49/43 dating to 2026-08-02, and this comment restated
    # it. None of the three figures reproduces. The date was the ISSUE's, not
    # the population's -- see the PROMOTIONS entry for how 43 came to agree
    # with a number that was also wrong.)*
    #
    # Every one of those is TRUE as a fact about a moment and FALSE as a
    # description of the note today, and a reader cannot tell a live objection
    # from a settled one.
    #
    # **This is ISS-0121 inverted.** That issue found the field sticky in the
    # other direction -- a row reviewed once read as reviewed forever, and all
    # ten owed rows were false -- and the renderer stopped reading the field
    # alone because of it. The same stickiness is here on the AUTHORING side.
    #
    # **The fix is not "the author flips it."** That is exactly what ADR-0011
    # exists to prevent: a verdict is the reviewer's, and self-clearing it
    # turns an independent gate into a formality. The gap is that *"the
    # findings were addressed"* had nowhere to go. `review_response:` is that
    # place -- the author records what was done, dated, WITHOUT touching the
    # verdict -- and this rule makes an unanswered verdict visible instead of
    # silently permanent.
    #
    # **It does not re-arm on `updated:`.** The obvious trigger -- `updated:`
    # later than `review_date:` -- was rejected twice over: ISS-0007 records
    # that an `updated:`-date heuristic re-arms a gate whenever a note is
    # edited for any reason, and `cockpit._verdict_is_owed` measured that
    # stamping a verdict IS an edit, so 85 of 103 verdicts in this corpus have
    # `updated <= review_date`. The discriminator is whether an answer was
    # recorded, which is a fact rather than a proxy for one.
    #: **It walks the FILES, not `note_index`** -- and reading the index was a
    #: rule that could not fire on a whole type. `ID_PREFIXES` has no `CHG`,
    #: and a change note's id is `CHG-YYYYMMDD-Slug` rather than `CHG-0000`, so
    #: `build_note_index` holds no change note at all. Measured after the fix:
    #: **8 of the 51 terminal owed verdicts are `CHG-*`**, and every `merged`
    #: one is -- so the rule's own promotion comment described a population it
    #: was structurally incapable of producing.
    #:
    #: `CHG-*` is one of the two types `../skills/independent-review/SKILL.md`
    #: names as a MANDATORY review trigger, which makes it the worst possible
    #: type to be blind to. Found by independent review, 2026-08-21.
    for path in sorted((root / "docs").rglob("*.md")):
        if "__templates__" in path.parts or "__bases__" in path.parts:
            continue
        fm = parse_frontmatter(path)
        if not isinstance(fm, dict):
            continue
        verdict = str(fm.get("review_verdict") or "").strip().lower()
        if verdict not in OWED_VERDICTS:
            continue
        the_id = str(fm.get("id") or "").strip().strip("\"'") or path.stem
        status = str((fm or {}).get("status") or "").strip().lower()
        #: A non-terminal note carrying `changes-requested` is ordinary work in
        #: flight. **Five of the 56** are that, and reporting them would say a
        #: reviewer's live objection is a defect in the record.
        if status not in REVIEW_TERMINAL_STATUSES:
            continue
        if has_value((fm or {}).get("review_response")):
            continue
        rel = path.relative_to(root).as_posix()

        promotion_emit(report, "REVIEW-STALE", grandfathered, the_id)(
            "REVIEW-STALE",
            "%s is '%s' and still carries review_verdict: %s with no review_response:; the verdict was "
            "true when written and describes the note today only if nothing was done about it -- record "
            "what was done in review_response: (the verdict stays the reviewer's, ADR-0011), or ask for "
            "a fresh pass (%s)" % (the_id, status, verdict, rel))

    # -- requirement lifecycle (QUALITY.md; close-out "Requirement advancement")
    def effective_status(the_id):
        for coll in (items.values() if isinstance(items, dict) else []):
            if isinstance(coll, dict) and isinstance(coll.get(the_id), dict):
                snap_status = str(coll[the_id].get("status", "") or "")
                if snap_status:
                    return snap_status
        if the_id in note_index:
            return str((note_index[the_id][1] or {}).get("status", "") or "")
        return ""

    def prefix_of(the_id):
        m = ID_RE.match(the_id)
        return m.group(1) if m else ""

    reqs_coll = items.get("requirements") if isinstance(items.get("requirements"), dict) else {}
    req_ids = {k for k in reqs_coll if prefix_of(k) == "REQ"}
    req_ids.update(nid for nid, (_p, nfm) in note_index.items() if note_type(nfm) == "requirement")

    feature_reqs = {}  # FEAT id -> set of REQ ids it claims to implement
    for fid, fentry in (items.get("features") or {}).items():
        if isinstance(fentry, dict):
            feature_reqs.setdefault(fid, set()).update(extract_ids(fentry.get("requirements")))
    for nid, (_p, nfm) in note_index.items():
        if note_type(nfm) == "feature":
            feature_reqs.setdefault(nid, set()).update(extract_ids((nfm or {}).get("requirements")))

    for req_id in sorted(req_ids):
        entry = reqs_coll.get(req_id) if isinstance(reqs_coll.get(req_id), dict) else {}
        note_path, fm = note_index.get(req_id, (None, {}))
        status = effective_status(req_id)
        # implementing features: the requirement's own `implements:` plus any feature claiming it
        feats = {f for f in set(extract_ids(entry.get("implements"))) | set(extract_ids((fm or {}).get("implements"))) if prefix_of(f) == "FEAT"}
        feats.update(fid for fid, reqs in feature_reqs.items() if req_id in reqs and prefix_of(fid) == "FEAT")
        feat_status = {f: effective_status(f) for f in feats}
        known = {f: s for f, s in feat_status.items() if s}
        all_resolved = bool(known) and all(s in RESOLVED_STATUSES for s in known.values())
        if status in REQ_UNADVANCED_STATUSES and all_resolved:
            report.error("REQ-STALE", "%s is '%s' but every implementing feature (%s) has reached a terminal status; advance it per close-out 'Requirement advancement' (tick criteria with evidence, reconcile departures, set implemented) or supersede it" % (req_id, status, ", ".join("%s=%s" % (f, known[f]) for f in sorted(known))))
        elif status == "draft" and any(s in FEATURE_ACTIVE_STATUSES for s in known.values()):
            active = sorted(f for f, s in known.items() if s in FEATURE_ACTIVE_STATUSES)
            report.warn("REQ-PREMATURE", "%s is still draft but %s is already being implemented; approve or amend the requirement first (feature-scaffold 'Requirement approval gate')" % (req_id, ", ".join(active)))
        # -- ADR-0007: `implements:` names at most one feature
        own_feats = sorted({
            f for f in (extract_ids(entry.get("implements")) + extract_ids((fm or {}).get("implements")))
            if prefix_of(f) == "FEAT"
        })
        if len(own_feats) > 1:
            report.error("REQ-OWNER", "%s implements %d features (%s) but a requirement names at most one (ADR-0007); split the requirement, or pick the true owner and drop the rest" % (req_id, len(own_feats), ", ".join(own_feats)))

        if status == "implemented" and note_path is not None:
            # `reconciled` (`- [~]`) counts toward the verification record and toward
            # box/criterion parity: STATUSES.md defines the gate as "ticked-with-evidence
            # OR reconciled", so a requirement that honestly reconciles a criterion it did
            # not deliver must not then be reported as missing a box for it.
            unticked, ticked, reconciled = count_acceptance_boxes(note_path, with_reconciled=True)
            ticked += reconciled
            criteria = entry.get("acceptance") or (fm or {}).get("acceptance") or []
            n_criteria = len(criteria) if isinstance(criteria, list) else 0
            # Forward-only, as for FEATURE-REQ: a requirement that went terminal
            # before the cutover is grandfathered to a warning (visible debt);
            # one advanced or touched afterwards is a build failure.
            emit = emit_for("REQ-BOXES", req_id)
            if unticked:
                emit("REQ-BOXES", "%s is '%s' (terminal) but %d acceptance criterion/criteria remain unticked (%s); tick with evidence or reconcile them" % (req_id, status, unticked, note_path.relative_to(root)))
            elif n_criteria and not (unticked + ticked):
                emit("REQ-BOXES", "%s is '%s' (terminal) with %d acceptance criteria but no verification record — its note has no ticked acceptance checkboxes (%s); add one box per criterion with an evidence pointer (SCHEMAS.md)" % (req_id, status, n_criteria, note_path.relative_to(root)))
            elif n_criteria and (unticked + ticked) != n_criteria:
                emit("REQ-BOXES", "%s is '%s' (terminal) with %d criteria of record but %d acceptance checkbox(es) (%s); SCHEMAS.md requires one box per criterion, so the verification record is partial" % (req_id, status, n_criteria, unticked + ticked, note_path.relative_to(root)))

    # -- ADR-0007 FEATURE-REQ: a feature may not be `done` while a requirement
    #    naming it still has an unresolved acceptance criterion. Forward-only.
    reqs_by_owner = {}   # FEAT id -> [(REQ id, note_path)]
    for req_id in sorted(req_ids):
        note_path, fm = note_index.get(req_id, (None, {}))
        if note_path is None:
            continue
        if effective_status(req_id) in DESCOPED_STATUSES:
            continue
        r_entry = reqs_coll.get(req_id) if isinstance(reqs_coll.get(req_id), dict) else {}
        owners = set(extract_ids(r_entry.get("implements"))) | set(extract_ids((fm or {}).get("implements")))
        for f in sorted(owners):
            if prefix_of(f) == "FEAT":
                reqs_by_owner.setdefault(f, []).append((req_id, note_path))

    for feat_id, owned in sorted(reqs_by_owner.items()):
        if effective_status(feat_id) != "done":
            continue
        f_path, f_fm = note_index.get(feat_id, (None, {}))
        unresolved = []
        for req_id, req_path in owned:
            unticked, ticked = count_acceptance_boxes(req_path)
            if unticked:
                unresolved.append("%s (%d unticked)" % (req_id, unticked))
        if not unresolved:
            continue
        emit = emit_for("FEATURE-REQ", feat_id)
        noun = ("a requirement it owns has" if len(unresolved) == 1
                else "requirements it owns have")
        emit("FEATURE-REQ", "%s is done but %s unresolved acceptance criteria: %s; tick with evidence, reconcile, or descope the requirement before closing the feature (ADR-0007)" % (feat_id, noun, ", ".join(unresolved)))

    # -- FEAT-0070 DESIGN-GATE: a feature naming a design that is not accepted.
    #
    #    "Design before code" is the phase's title, and this is the only
    #    mechanical part of it. A WARNING, on the same reasoning as
    #    ACCEPT-STALE and independent review: the judgment being gated
    #    (is this design right?) cannot be automated, and a blocking gate on
    #    it gets cleared to unblock the build rather than because somebody
    #    looked. Escalation is deferred until the convention has been lived
    #    with, which is ADR-0011's path.
    #
    #    Only while the feature is PAST the pending band: naming a design you
    #    have not accepted yet is the normal state of planning, and warning
    #    about it would fire on every feature the moment it was written.
    _PENDING = {"backlog", "planned", "deferred", "cancelled", "superseded"}
    for feat_id in sorted(i for i in note_index if prefix_of(i) == "FEAT"):
        f_path, f_fm = note_index.get(feat_id, (None, {}))
        if f_path is None:
            continue
        if effective_status(feat_id) in _PENDING:
            continue
        for des_id in extract_ids((f_fm or {}).get("design")):
            if prefix_of(des_id) != "DES":
                continue
            d_path, d_fm = note_index.get(des_id, (None, {}))
            if d_path is None:
                report.warn("DESIGN-GATE", "%s names design %s, which is not in the corpus (%s)" % (
                    feat_id, des_id, f_path.relative_to(root)))
                continue
            d_status = str((d_fm or {}).get("status") or "").strip().strip('"').lower()
            # `accepted` is the gate, but it is not the only status PAST it:
            # STATUSES.md's progression is `proposed -> accepted ->
            # implemented`, and `superseded` means a later design replaced one
            # that had been accepted. Warning on those was the first cut, and
            # it fired five times on this corpus the moment it was written —
            # every one a false positive. A nag that fires wrongly is the
            # fastest way to teach somebody to ignore it, which is the whole
            # argument for making these warnings rather than errors.
            if d_status not in {"accepted", "implemented", "superseded"}:
                report.warn("DESIGN-GATE", "%s has left the pending band but its design %s is '%s' — never accepted; accept the design or drop the `design:` link (%s)" % (
                    feat_id, des_id, d_status or "unset", f_path.relative_to(root)))

    # -- FEAT-0064 ACCEPT-STALE: a `done` feature that asked for acceptance and
    #    has not had it, for longer than the staleness window.
    #
    #    A WARNING, never an error, and that is the phase's whole argument:
    #    acceptance is the one judgment that cannot be automated, and a gate
    #    that BLOCKS on it becomes a rubber stamp — somebody clears it to get
    #    the build green rather than because they looked. So it nags, visibly
    #    and forever, and never stops the work.
    #
    #    Same shape independent review took (warning first, ADR-0011's deadline
    #    mechanism only if it earns one), and proposed upstream on that basis.
    for feat_id in sorted(i for i in note_index if prefix_of(i) == "FEAT"):
        f_path, f_fm = note_index.get(feat_id, (None, {}))
        if f_path is None or effective_status(feat_id) != "done":
            continue
        if str((f_fm or {}).get("acceptance") or "").strip().lower() != "requested":
            continue
        # Age from `updated:`, the only date every note carries. A feature
        # closed today and asking for acceptance is not yet debt.
        # `_parse_date` / `_today` rather than a fresh datetime import: this
        # file has its own helpers and a malformed date must be skipped, not
        # raise, on a validator that walks the whole corpus.
        when = _parse_date((f_fm or {}).get("updated"))
        if when is None:
            continue
        age = (_today() - when).days
        if age <= staleness_days:
            continue
        report.warn("ACCEPT-STALE", "%s is done and has asked for acceptance for %d days (threshold %d); go through its criteria in the cockpit or drop the request (%s)" % (
            feat_id, age, staleness_days, f_path.relative_to(root)))

    # -- ISS-0357 PHASE-CHILDREN / PHASE-BOXES: a closed phase must have closed
    #    its children and recorded evidence for its exit criteria.
    #
    #    Both gates read the *children* — every note whose `phase:` names the phase —
    #    rather than the phase's own `features:` list. The drift these were written for
    #    was entirely in children left pointing at a phase after their owning feature
    #    had moved on (six PHASE-011 notes whose features had migrated to PHASE-015);
    #    a features-list check sees nothing wrong in that shape.
    #
    #    `deferred` is unresolved on purpose (STATUSES.md, "Deferral and re-adoption"):
    #    parking an item does not close the phase that owns it. Re-home a deferred item
    #    to the phase that will carry it — usually PHASE-999 — and the gate is satisfied
    #    by the relationship rather than by the word.
    #
    #    PHASE_RESOLVED and CLOSED_PHASE_STATUSES are module-level constants, checked
    #    against ALLOWED_STATUS by validate_status_tables (STATUS-TABLE). They used to
    #    be locals here, which is precisely why ISS-0011 went unnoticed: no test could
    #    reach them.

    # -- ISS-0117 SNAPSHOT-MEMBERSHIP: the note and the snapshot agree about
    #    which tasks a feature owns.
    #
    #    PARENT-BACKLINK looks down the link from the child; nothing looked at
    #    the snapshot's own copy of the list. FEAT-0081 spent four review rounds
    #    with five tasks in `items.features.*.tasks` against thirteen everywhere
    #    else — twice recorded as repaired without being repaired, because both
    #    attempts were string replaces whose pattern no longer matched and
    #    neither asserted the match. `SNAPSHOT.yaml` was in the diff each time,
    #    so a "was the file edited" check could not see it either.
    #
    #    ADR-0009 makes the note the authored source of state, so the note wins
    #    and the snapshot is what gets corrected. Only TASK ids are compared:
    #    a `tasks:` list that mentions another id type is a different defect.
    # ADR-0048 (project-os-dev ISS-0095): with `retention.derive_lists` the
    # sync writes every reverse list from the child's own field, so a list that
    # disagrees is the sync's to fix, and `sync-snapshot.py --check` (in CI and
    # before every commit and stop) is what reports it. These three checks
    # would tell the author to hand-edit a list nobody writes by hand.
    _ret = snap.get("retention") if isinstance(snap, dict) else None
    lists_derived = bool(isinstance(_ret, dict) and _ret.get("derive_lists"))
    snap_features = ((items or {}).get("features") or {}) if not lists_derived else {}
    for feat_id, entry in sorted(snap_features.items()):
        if not isinstance(entry, dict):
            continue
        note = note_index.get(feat_id)
        if note is None:
            continue
        note_tasks = {t for t in extract_ids((note[1] or {}).get("tasks"))
                      if prefix_of(t) == "TASK"}
        snap_tasks = {t for t in extract_ids(entry.get("tasks"))
                      if prefix_of(t) == "TASK"}
        if not note_tasks and not snap_tasks:
            continue
        missing = sorted(note_tasks - snap_tasks)
        extra = sorted(snap_tasks - note_tasks)
        if missing or extra:
            bits = []
            if missing:
                bits.append("missing from the snapshot: %s" % ", ".join(missing))
            if extra:
                bits.append("in the snapshot but not the note: %s" % ", ".join(extra))
            emit = emit_for("SNAPSHOT-MEMBERSHIP", feat_id)
            emit("SNAPSHOT-MEMBERSHIP", "%s: SNAPSHOT.yaml and the note disagree about which tasks it owns (%s); the note is the authored source (ADR-0009), so correct the snapshot (%s)" % (
                feat_id, "; ".join(bits), note[0].relative_to(root)))

    # -- ISS-0112 PARENT-BACKLINK: a relationship declared on one end must be
    #    declared on the other.
    #
    #    FEAT-0081 was closed as `done` while its note listed three of its five
    #    tasks and none of the issues it fixed: the tasks named their parent, the
    #    snapshot agreed with the tasks, and the feature knew about neither. Every
    #    gate in the repo passed. Membership is curation `sync-snapshot.py`
    #    deliberately leaves alone, and nothing looked back down the link — so the
    #    feature's Acceptance section was missing criteria for half its delivered
    #    behaviour and no check could tell.
    #
    #    Deliberately narrow. A task naming a feature as `parent:` must appear in
    #    that feature's `tasks:`; an issue naming one must appear in its `fixes:`
    #    or `issues:`. Those are the two shapes this repo actually uses, and a
    #    check that accepted any mention (`related:` counts!) would pass the drift
    #    it exists to catch.
    for child_id, (c_path, c_fm) in sorted(note_index.items()):
        ctype = note_type(c_fm)
        back_fields = {"task": ("tasks",), "issue": ("fixes", "issues")}.get(ctype)
        if lists_derived and ctype == "task":
            continue
        if not back_fields:
            continue
        for parent_id in extract_ids((c_fm or {}).get("parent")):
            if prefix_of(parent_id) != "FEAT":
                continue
            parent = note_index.get(parent_id)
            if parent is None:
                continue          # DANGLING-LINK owns the missing-note case
            p_fm = parent[1] or {}
            named = set()
            for field in back_fields:
                named.update(extract_ids(p_fm.get(field)))
            if child_id not in named:
                emit = emit_for("PARENT-BACKLINK", child_id)
                emit("PARENT-BACKLINK", "%s declares parent: %s, but %s does not name it in %s; add it, or drop the parent (%s)" % (
                    child_id, parent_id, parent_id,
                    " / ".join("`%s:`" % f for f in back_fields),
                    c_path.relative_to(root)))

    # -- ISS-0096 CITES-SUPERSEDED: work in flight that links to a note that
    #    has been replaced. derive-pointers.py stamps the old note, so an agent
    #    who opens it is told; this tells the one who only follows the link.
    #    Only in-flight notes are judged, and only their link fields: a closed
    #    ticket or an accepted ADR citing its predecessor is history, not a
    #    wrong turn.
    in_flight = {"backlog", "doing", "review", "planned", "active", "open", "triage", "draft", "proposed", "approved"}
    cite_fields = tuple(f for f in RELATIONSHIP_FIELDS if f not in ("supersedes", "superseded")) + ("related",)
    for nid, (n_path, n_fm) in sorted(note_index.items()):
        if str((n_fm or {}).get("status", "")).strip() not in in_flight:
            continue
        #: A parent's `tasks:` and a phase's lists hold its children, and a
        #: superseded child still belongs to it: that is not a wrong turn.
        own_children = ("tasks", "features", "issues", "requirements") if prefix_of(nid) == "PHASE" else ("tasks",)
        for field in (f for f in cite_fields if f not in own_children):
            for ref in extract_ids((n_fm or {}).get(field)):
                target = note_index.get(ref)
                if ref == nid or target is None or str((target[1] or {}).get("status", "")).strip() != "superseded":
                    continue
                by = extract_ids((target[1] or {}).get("superseded_by")) or extract_ids((target[1] or {}).get("superseded"))
                report.warn(
                    "CITES-SUPERSEDED", "%s links to %s in `%s:`, and %s is superseded%s; link the note that replaced it (%s)" % (
                        nid, ref, field, ref, " by %s" % ", ".join(by) if by else "", n_path.relative_to(root)))

    children_by_phase = {}   # PHASE id -> [(child id, child status)]
    for child_id, (_c_path, c_fm) in note_index.items():
        ctype = note_type(c_fm)
        if ctype not in PHASE_RESOLVED:
            continue
        for ph_id in extract_ids((c_fm or {}).get("phase")):
            if prefix_of(ph_id) == "PHASE":
                children_by_phase.setdefault(ph_id, []).append((child_id, ctype))

    for ph_id, (ph_path, ph_fm) in sorted(note_index.items()):
        if note_type(ph_fm) != "phase":
            continue
        ph_status = effective_status(ph_id)
        if ph_status not in CLOSED_PHASE_STATUSES:
            continue
        open_children = sorted(
            "%s (%s)" % (cid, effective_status(cid) or "?")
            for cid, ctype in children_by_phase.get(ph_id, [])
            if effective_status(cid) not in PHASE_RESOLVED[ctype]
        )
        if open_children:
            emit = emit_for("PHASE-CHILDREN", ph_id)
            emit("PHASE-CHILDREN", "%s is '%s' but %d item(s) still name it as their phase without a resolved status: %s; resolve them, or re-home each to the phase that now owns its work (%s)" % (
                ph_id, ph_status, len(open_children), ", ".join(open_children), ph_path.relative_to(root)))

        if ph_status != "done":
            continue   # a superseded phase's criteria moved to its successor
        unticked, ticked, reconciled = count_acceptance_boxes(
            ph_path, heading=r"Exit\b", require_heading=True, with_reconciled=True)
        emit = emit_for("PHASE-BOXES", ph_id)
        if unticked:
            emit("PHASE-BOXES", "%s is done but %d exit criterion/criteria remain unticked (%s); tick each with an evidence pointer, or mark it `- [~]` with the reason it was cut" % (
                ph_id, unticked, ph_path.relative_to(root)))
        elif not (ticked or reconciled):
            # Without this, `require_heading` makes the gate vacuous exactly where it
            # matters most: a done phase with no Exit section — or one whose heading
            # was renamed — scored (0, 0) and passed silently. "No criteria recorded"
            # is the same missing-evidence failure as "criteria left unticked".
            #
            # `reconciled` is counted here so an all-`[~]` phase is not reported as
            # having no criteria: it recorded every one of them and delivered none,
            # which is a different (and honestly documented) state.
            emit("PHASE-BOXES", "%s is done but records no exit criteria (%s); add an `## Exit Criteria` section with one checkbox per criterion, each ticked with an evidence pointer or marked `- [~]` with the reason it was cut" % (
                ph_id, ph_path.relative_to(root)))

    # -- deferred notes must stay in the snapshot (SNAPSHOT.md retention)
    for item_id, (path, fm) in sorted(note_index.items()):
        if str((fm or {}).get("status", "") or "") != "deferred":
            continue
        if not ID_RE.match(item_id) or ID_RE.match(item_id).group(1) not in ("TASK", "ISS", "REQ", "FEAT", "PHASE"):
            continue
        in_snapshot = any(isinstance(c, dict) and item_id in c for c in items.values()) if isinstance(items, dict) else False
        if not in_snapshot:
            report.error("DEFER-RETENTION", "%s is deferred but missing from SNAPSHOT.yaml; deferred items are active and never pruned (%s)" % (item_id, path.relative_to(root)))

    for _platform, _ids in sorted(_preparing_conflicts(note_index).items()):
        report.error(
            "RELEASE-PREPARING",
            "%s release(s) are preparing for platform '%s' at once (%s); "
            "ADR-0037's ledger is one per platform, so a verdict recorded now "
            "would belong to neither -- ship one, or branch"
            % (len(_ids), _platform or "(all)", ", ".join(_ids)))

    # -- counter integrity (snapshot IDs and note IDs)
    if path_alias_items:
        report.warn("PATH-ALIAS", "%d item(s) use legacy `path:` instead of `file:` (e.g. %s); prefer `file:` per SNAPSHOT.md" % (len(path_alias_items), path_alias_items[0]))

    def check_counter(the_id, origin):
        m = ID_RE.match(the_id)
        if not m:
            return
        prefix, digits = m.group(1), m.group(2)
        num = int(digits)
        if is_sentinel_id(digits):
            return  # PHASE-999 / PHASE-0999 parking lot
        limit = counters.get(prefix)
        if isinstance(limit, str) and limit.isdigit():
            limit = int(limit)
        if isinstance(limit, int) and num > limit:
            report.error("COUNTER", "%s (%s) exceeds counters.%s = %s in SNAPSHOT.yaml" % (the_id, origin, prefix, limit))

    for sid in all_snapshot_ids:
        check_counter(sid, "snapshot")
    for nid in sorted(note_index):
        check_counter(nid, str(note_index[nid][0].relative_to(root)))

    # -- metrics counts (computed vs recorded; SNAPSHOT.md "Metrics")
    metrics = snap.get("metrics") or {}
    counts = metrics.get("counts") if isinstance(metrics, dict) else None
    if isinstance(counts, dict):
        computed = compute_metric_counts(items, note_index, note_claimants)
        for key in sorted(counts):
            if key not in computed:
                continue
            val = counts[key]
            try:
                recorded = int(val)
            except (TypeError, ValueError):
                report.error("METRICS", "metrics.counts.%s is not an integer: %r" % (key, val))
                continue
            if recorded != computed[key]:
                report.error("METRICS", "metrics.counts.%s is %d but computed %d (run validate-docs.sh --fix-metrics)" % (key, recorded, computed[key]))

    # -- independent-review fields (QUALITY.md "Independent review (clean-context)")
    for coll_name, settled in sorted(REVIEW_SETTLED_STATUSES.items()):
        coll = items.get(coll_name) or {}
        if not isinstance(coll, dict):
            continue
        for item_id, entry in coll.items():
            if not isinstance(entry, dict):
                continue
            status = str(entry.get("status", ""))
            if status not in settled:
                continue
            file_rel = entry.get("file") or entry.get("path") or ""
            fm = parse_frontmatter(root / file_rel) or {} if file_rel and (root / file_rel).is_file() else {}
            verdict = str(fm.get("review_verdict", "") or entry.get("review_verdict", "") or "").strip()
            if verdict == "changes-requested":
                report.error("REVIEW", "%s is '%s' but review_verdict is changes-requested" % (item_id, status))
            elif verdict and verdict != "approved":
                # project-os-dev ISS-0025: any other word used to pass as a review.
                report.error("REVIEW", "%s is '%s' with review_verdict '%s'; a close-out review's verdict "
                             "is approved or changes-requested (QUALITY.md)" % (item_id, status, verdict))
            elif not verdict:
                promotion_emit(report, "REVIEW", grandfathered, item_id)(
                    "REVIEW",
                    "%s is '%s' without independent review (reviewed_by/review_verdict); see QUALITY.md "
                    "— becomes an error on %s (ADR-0011)" % (item_id, status, PROMOTIONS["REVIEW"]))

    # -- focus resolution
    focus = snap.get("focus") or {}
    if isinstance(focus, dict):
        for key in ("feature", "task", "issue", "phase"):
            for ref in extract_ids(focus.get(key, "")):
                if not resolves(ref):
                    report.error("FOCUS", "focus.%s = %s resolves to no snapshot item or note" % (key, ref))

    # -- project-os-dev ISS-0084 FOCUS-MEMBERSHIP and TASK-MEMBERSHIP: work in
    #    progress has a snapshot entry of its own.
    #
    #    FOCUS above accepts an id that resolves to a note, and
    #    SNAPSHOT-MEMBERSHIP compares a feature's `tasks:` list in the note with
    #    the same list in the snapshot. Neither sees a task that both lists name
    #    but that has no `items.tasks` entry: on 2026-09-24 five such tasks,
    #    one of them `focus.task`, passed every gate, and the session-start
    #    orientation and the close-out hook both lost them. The cause was a
    #    string replace that matched nothing, as in ISS-0117.
    def in_items(ref_id):
        return any(isinstance(c, dict) and ref_id in c for c in items.values())

    if isinstance(focus, dict):
        for key in ("feature", "task", "issue", "phase"):
            for ref in extract_ids(focus.get(key, "")):
                if ref in note_index and not in_items(ref):
                    promotion_emit(report, "FOCUS-MEMBERSHIP", grandfathered, ref)(
                        "FOCUS-MEMBERSHIP", "focus.%s = %s has a note but no entry in SNAPSHOT.yaml `items`; "
                        "add one, since the session-start orientation and the close-out hook read the snapshot (%s)"
                        % (key, ref, note_index[ref][0].relative_to(root)))

    PARENT_SETTLED = {"done", "cancelled", "superseded", "fixed", "declined", "deferred", "implemented", "retired"}
    snap_tasks_coll = items.get("tasks") if isinstance(items.get("tasks"), dict) else {}
    flagged = set()
    for coll in (("features", "phases", "issues") if not lists_derived else ()):
        for parent_id, entry in sorted(((items or {}).get(coll) or {}).items()):
            if not isinstance(entry, dict) or str(entry.get("status", "")) in PARENT_SETTLED:
                continue
            for ref in extract_ids(entry.get("tasks")):
                if prefix_of(ref) != "TASK" or ref in snap_tasks_coll or ref in flagged or ref not in note_index:
                    continue
                if str((note_index[ref][1] or {}).get("status", "")) not in ("backlog", "doing"):
                    continue
                flagged.add(ref)
                promotion_emit(report, "TASK-MEMBERSHIP", grandfathered, ref)(
                    "TASK-MEMBERSHIP", "%s is '%s' and %s lists it, but it has no entry under `items.tasks` in "
                    "SNAPSHOT.yaml; add one (%s)" % (ref, note_index[ref][1].get("status"), parent_id,
                                                    note_index[ref][0].relative_to(root)))

    # -- note frontmatter link integrity for notes referenced by the snapshot
    for item_id, (path, fm) in sorted(note_index.items()):
        if not fm:
            continue
        in_snapshot = any(isinstance(c, dict) and item_id in c for c in items.values()) if isinstance(items, dict) else False
        if not in_snapshot:
            continue  # archived notes may reference pruned history; docs-audit covers them
        for field in RELATIONSHIP_FIELDS:
            for ref in extract_ids(fm.get(field)):
                if not resolves(ref):
                    report.error("LINK", "%s frontmatter %s references %s which resolves to no snapshot item or note (%s)" % (item_id, field, ref, path.relative_to(root)))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate project-os SNAPSHOT.yaml <-> docs/ consistency.")
    ap.add_argument("--repo-root", default=None, help="Repo root (default: nearest ancestor with SNAPSHOT.yaml)")
    ap.add_argument("--quiet", action="store_true", help="Suppress warnings and the success line")
    ap.add_argument("--changed", action="store_true",
                    help="Print only findings about files changed since HEAD, with a count of the rest; "
                         "the exit status still counts every error")
    ap.add_argument("--fix-metrics", action="store_true", help="Rewrite metrics.counts to the computed counts before validating")
    ap.add_argument("--release", action="store_true",
                    help="The release check: every finding of a rule past its PROMOTIONS date is an error, "
                         "and so is an expired waiver. Without it, a finding listed under old: in "
                         "tools/GRANDFATHERED.yaml warns and any other finding of the rule is an error")
    ap.add_argument("--self-check", action="store_true", help="Run only the validator's internal consistency checks (STATUS-TABLE) and exit; needs no repo")
    args = ap.parse_args(argv)
    global RELEASE_MODE
    RELEASE_MODE = bool(args.release)

    # Internal-consistency only: no SNAPSHOT.yaml, no docs/, no repo at all.
    #
    # This is what TST-0002 executes, and the separation is deliberate. Pointing
    # that note at the full validator deadlocked: its `command:` reported every
    # repo error, so the moment run-tests stamped it `failing` the VERIFY gate on
    # the issue linking it became one more error, and no subsequent run could
    # ever return 0. A test that gates on its own result cannot converge. Scope
    # each test note to the invariant it actually names -- TST-0001 already owns
    # "the whole repo validates".
    if args.self_check:
        report = Report()
        validate_status_tables(report)
        for line in report.errors:
            print(line)
        if report.errors:
            print("validate-docs: FAIL (%d error%s)" % (len(report.errors), "s" if len(report.errors) != 1 else ""))
            return 1
        if not args.quiet:
            print("validate-docs: self-check OK (status tables consistent)")
        return 0

    if args.repo_root:
        root = Path(args.repo_root).resolve()
    else:
        root = Path.cwd().resolve()
        while root != root.parent and not (root / "SNAPSHOT.yaml").is_file():
            root = root.parent
    if not (root / "SNAPSHOT.yaml").is_file():
        print("validate-docs: no SNAPSHOT.yaml found from %s upward" % Path.cwd(), file=sys.stderr)
        return 2

    if args.fix_metrics:
        try:
            for change in fix_metrics(root):
                print("validate-docs: fixed metrics.counts.%s" % change)
        except Exception as exc:  # noqa: BLE001
            print("validate-docs: --fix-metrics failed: %s" % exc, file=sys.stderr)
            return 2

    report = Report()
    try:
        validate(root, report)
    except Exception as exc:  # noqa: BLE001
        print("validate-docs: internal error: %s" % exc, file=sys.stderr)
        return 2

    errors, warnings = report.errors, report.warnings
    hidden_errors = hidden_warnings = 0
    if args.changed:
        #: project-os-dev ISS-0091/ISS-0094: while working, show what this
        #: change is about. The exit status still counts every error, so a
        #: hidden one cannot make a commit pass.
        about = changed_since_head(root)
        errors = [l for l in report.errors if _mentions(l, about)]
        warnings = [l for l in report.warnings if _mentions(l, about)]
        hidden_errors = len(report.errors) - len(errors)
        hidden_warnings = len(report.warnings) - len(warnings)
    for line in errors:
        print(line)
    if not args.quiet:
        for line in warnings:
            print(line)
        if hidden_errors or hidden_warnings:
            print("validate-docs: %d error(s) and %d warning(s) about files not changed since HEAD "
                  "are not shown (--changed); run without it to see them" % (hidden_errors, hidden_warnings))
        if report.released_hidden:
            print("validate-docs: %d finding(s) about notes finished when %s was released not shown; "
                  "a newer note that changes one carries the finding (ADR-0048)"
                  % (report.released_hidden, report.release_tag))
        if report.archived_hidden:
            print("validate-docs: %d finding(s) about archived notes not shown; only structural "
                  "checks judge docs/archive/ (ISS-0091)" % report.archived_hidden)
        if report.unlisted and not RELEASE_MODE:
            print("validate-docs: %d rule(s) past their date have no list of this repo's old findings "
                  "(%s), so all their findings warn. Record the list with: python3 "
                  "tools/scripts/grandfather.py --old (the pre-commit hook runs it); after that a new "
                  "finding of these rules is an error" % (len(report.unlisted), ", ".join(sorted(report.unlisted))))
        if report.old_words:
            print("validate-docs: %d OWNER-WORDS finding(s) not shown, in notes not changed since the "
                  "rule arrived; only a note created or updated since then is an error (ADR-0051)"
                  % report.old_words)
        if report.predating:
            print("validate-docs: %d finding(s) not shown, about notes finished before their rule "
                  "arrived (%s); ADR-0048" % (sum(report.predating.values()), ", ".join(
                      "%s %d" % kv for kv in sorted(report.predating.items()))))
    # Run from validate-docs.sh, this is one step of several, and the script
    # prints the verdict for all of them last. A line reading "validate-docs:
    # OK" here was taken for the whole answer while a later step failed
    # (project-os-dev ISS-0089), so the step says it is only the notes.
    name = "validate-docs [notes]" if os.environ.get("PROJECT_OS_VALIDATE_STEP") == "1" else "validate-docs"
    if report.errors:
        print("%s: FAIL (%d error%s)" % (name, len(report.errors), "s" if len(report.errors) != 1 else ""))
        return 1
    if not args.quiet:
        print("%s: OK (%s)" % (name, root))
    return 0


if __name__ == "__main__":
    sys.exit(main())
