#!/usr/bin/env python3
"""Generate tools/GRANDFATHERED.yaml — the debt a gate carried when it was promoted.

ADR-0011 clause 3 says a check is promoted to error only once the fleet carries
zero findings for it, so promotion is a no-op on the day it lands. Where that is
not achievable in one pass (clearing REQ-BOXES means ~900 individual criterion
judgements about work that closed months ago), the honest alternative is an
explicit, auditable exemption list rather than a silent severity downgrade.

This replaces the previous date-based grandfathering (`FEATURE_REQ_GATE_FROM`
compared against each note's `updated:`), which had two defects:

  * it keyed on when a note was last *edited*, not when the item closed, so
    editing a grandfathered note for any reason re-armed the gate on it;
  * a stale or malformed `updated:` silently exempted an item forever.

The ledger names IDs. It only shrinks — delete an entry when the debt is paid —
and an entry for an item that no longer violates anything is inert.

Run with no ledger present (or `--refresh`, which ignores the existing one) so
the generator sees the true violation set.

The file's second section, `old:`, is written by `--old` (project-os-dev
TASK-0234). For each rule in the validator's PROMOTIONS table whose date has
passed and which has no list yet, it lists the findings the validator reports
for that rule now, even when there are none. The validator then warns for a
listed finding and errors for any other finding of the rule, except under
`validate-docs.sh --release`, where every finding of the rule is an error.
`--old` never changes `gates:` or a list that already exists, and writes
nothing when no rule lacks a list. The pre-commit hook runs it.

Usage:
    grandfather.py [--repo-root PATH] [--write] [--refresh]
    grandfather.py [--repo-root PATH] --old [--quiet]
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

#: Gates that support grandfathering. VERIFY joined the list when ADR-0008 made
#: issue `fixed` terminal, which newly gated every issue that had been sitting in
#: the old `fixed` limbo — debt that predates the promotion by months.
GATES = ("VERIFY", "REQ-BOXES", "FEATURE-REQ", "TEST-FIELDS", "WAIVER")

LEDGER_REL = "tools/GRANDFATHERED.yaml"
_ID_RE = re.compile(r"\b((?:ADR|FEAT|ISS|PHASE|REQ|RISK|REL|TASK|TST|WF)-\d{2,})\b")
_LINE_RE = re.compile(r"^(?:ERROR|WARN)\s+\[([A-Z-]+)\]\s+(.*)$")


def collect(root: Path, refresh: bool) -> dict[str, dict[str, str]]:
    """Run the validator with no ledger in force and bucket findings by gate."""
    ledger = root / LEDGER_REL
    stashed = None
    if refresh and ledger.is_file():
        fd, stashed = tempfile.mkstemp(prefix="grandfather-", suffix=".yaml")
        os.close(fd)
        ledger.replace(stashed)
    try:
        proc = subprocess.run(
            [sys.executable, str(root / "tools/scripts/validate-docs.py"), "--repo-root", str(root)],
            capture_output=True, text=True,
        )
        out = (proc.stdout or "") + (proc.stderr or "")
    finally:
        if stashed:
            Path(stashed).replace(ledger)

    found: dict[str, dict[str, str]] = {g: {} for g in GATES}
    for line in out.splitlines():
        m = _LINE_RE.match(line.strip())
        if not m:
            continue
        gate, msg = m.group(1), m.group(2)
        if gate not in GATES:
            continue
        ids = _ID_RE.findall(msg)
        if ids:
            # The first ID in the message is the item being gated; the rest are
            # the things it is gated *on* (a linked test, an owned requirement).
            found[gate].setdefault(ids[0], msg.strip())
    return found


HEADER = [
    "# Grandfather ledger: findings the validator reports as warnings, not errors.",
    "#",
    "# Read by tools/scripts/validate-docs.py. It has two sections.",
    "#",
    "# gates: lists, for each gate, the items that already broke it when it became",
    "# an error. A listed item warns for that gate everywhere, the release check",
    "# included; every other item is an error. Editing a listed note does not",
    "# re-arm the gate on it, and editing an unlisted note does not exempt it.",
    "# Regenerate with:",
    "#     python3 tools/scripts/grandfather.py --write --refresh",
    "#",
    "# old: lists, for each rule in the validator's PROMOTIONS table, the findings",
    "# this repo already had when the rule's date passed. At a commit, a push and",
    "# in CI a listed finding warns and any other finding of the rule is an error.",
    "# Under validate-docs.sh --release every finding of the rule is an error.",
    "# The pre-commit hook writes a rule's list once, with:",
    "#     python3 tools/scripts/grandfather.py --old",
    "# and never adds to it.",
    "#",
    "# Both sections only shrink. When a finding is cleared, delete its line; a",
    "# stale entry is inert but misleading.",
    "#",
    "# ADR-0011 clause 3 prefers clearing debt to listing it. Entries here are an",
    "# admission that the debt was not cleared, and each one is a small backlog item.",
]

#: Written above the lists when `--old` adds an `old:` section to a file whose
#: header predates it.
OLD_COMMENT = [
    "  # The findings this repo already had when each rule's date passed",
    "  # (grandfather.py --old). A listed finding warns at a commit, a push and",
    "  # in CI; any other finding of the rule is an error. Under",
    "  # validate-docs.sh --release every finding of the rule is an error.",
    "  # Delete an entry when its finding is cleared.",
]


def old_section(text: str) -> tuple[int, int] | None:
    """(first, end) line indexes of the top-level `old:` section, or None.

    The section runs from its `old:` line to the next line that starts at
    column 0 and is neither blank nor a comment.
    """
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if re.match(r"^old:(\s|$)", line):
            end = i + 1
            while end < len(lines) and (not lines[end].strip() or lines[end][0] in " \t#"):
                end += 1
            while end > i + 1 and not lines[end - 1].strip():
                end -= 1          # trailing blank lines stay outside the section
            return i, end
    return None


def render(found: dict[str, dict[str, str]], cutover: str, old_text: str = "") -> str:
    """The whole file for `--write`: the header, then `gates:`, then the
    `old:` section copied unchanged from the existing file (`old_text`)."""
    total = sum(len(v) for v in found.values())
    lines = HEADER + [
        "version: 1",
        'cutover: "%s"' % cutover,
        "count: %d" % total,
        "gates:",
    ]
    for gate in GATES:
        entries = found.get(gate) or {}
        if not entries:
            lines.append("  %s: {}" % gate)
            continue
        lines.append("  %s:" % gate)
        for item_id in sorted(entries):
            reason = entries[item_id].replace('"', "'")
            if len(reason) > 150:
                reason = reason[:147] + "..."
            lines.append('    %s: "%s"' % (item_id, reason))
    text = "\n".join(lines) + "\n"
    if old_text:
        text += old_text if old_text.endswith("\n") else old_text + "\n"
    return text


def load_validator(root: Path):
    """The repo's own validate-docs.py, imported as a module."""
    path = root / "tools/scripts/validate-docs.py"
    spec = importlib.util.spec_from_file_location("validate_docs_for_grandfather", path)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


def yaml_string(key: str) -> str:
    """`key` as a YAML scalar both PyYAML and the validator's subset parser read back unchanged."""
    key = key.replace("\n", " ")
    if '"' not in key and "\\" not in key:
        return '"%s"' % key
    return "'%s'" % key.replace("'", "''")


def record_old(root: Path, vd=None) -> tuple[str, list[str]]:
    """Write an `old:` list for each rule past its date that has none.

    Returns (what happened, the rules written). `vd` is the validator module;
    a test passes one whose clock it has set. Nothing is written when no rule
    past its date lacks a list, so a repo with no such rule gets no file.
    """
    vd = vd or load_validator(root)
    if not hasattr(vd, "load_old_findings"):
        return "this repo's validate-docs.py predates old: lists; sync the template", []
    today = vd._today().isoformat()
    listed = vd.load_old_findings(root)
    missing = sorted(g for g, day in vd.PROMOTIONS.items() if day <= today and g not in listed)
    if not missing:
        return "every rule past its date has an old: list", []

    report = vd.Report()
    vd.validate(root, report)
    blocks = []
    for gate in missing:
        keys = sorted(report.promoted.get(gate, ()))
        if not keys:
            blocks.append("  %s: []\n" % gate)
            continue
        blocks.append("  %s:\n" % gate + "".join("    - %s\n" % yaml_string(k) for k in keys))

    path = root / LEDGER_REL
    if not path.is_file():
        text = "\n".join(HEADER) + "\nversion: 1\ngates: {}\nold:\n" + "".join(blocks)
    else:
        text = path.read_text(encoding="utf-8")
        span = old_section(text)
        if span is None:
            if text and not text.endswith("\n"):
                text += "\n"
            text += "old:\n" + "\n".join(OLD_COMMENT) + "\n" + "".join(blocks)
        else:
            lines = text.splitlines(keepends=True)
            first, end = span
            head = lines[first]
            if head.strip() != "old:":        # `old: {}` or `old: []`, written by hand
                head = "old:\n"
            body = lines[first + 1:end]
            if body and not body[-1].endswith("\n"):
                body[-1] += "\n"
            lines[first:end] = [head] + body + blocks
            text = "".join(lines)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    counts = ", ".join("%s %d" % (g, len(report.promoted.get(g, ()))) for g in missing)
    return "wrote %s: old: lists for %s" % (LEDGER_REL, counts), missing


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate the grandfather ledger.")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--write", action="store_true", help="Write the ledger (default: print)")
    ap.add_argument("--refresh", action="store_true",
                    help="Ignore any existing ledger while collecting, so the true violation set is seen")
    ap.add_argument("--cutover", default="2026-07-25")
    ap.add_argument("--old", action="store_true",
                    help="Write the old: list of each rule past its PROMOTIONS date that has none")
    ap.add_argument("--quiet", action="store_true", help="With --old, print only when the file was written")
    args = ap.parse_args(argv)

    root = Path(args.repo_root).resolve()
    if not (root / "SNAPSHOT.yaml").is_file():
        print("grandfather: no SNAPSHOT.yaml at %s" % root, file=sys.stderr)
        return 2

    if args.old:
        try:
            what, written = record_old(root)
        except Exception as exc:  # noqa: BLE001
            print("grandfather: --old failed: %s" % exc, file=sys.stderr)
            return 2
        if written or not args.quiet:
            print("grandfather: %s" % what)
        return 0

    ledger = root / LEDGER_REL
    existing = ledger.read_text(encoding="utf-8") if ledger.is_file() else ""
    span = old_section(existing)
    old_text = "".join(existing.splitlines(keepends=True)[span[0]:span[1]]) if span else ""

    found = collect(root, args.refresh)
    text = render(found, args.cutover, old_text)
    total = sum(len(v) for v in found.values())
    if args.write:
        if total == 0 and not old_text:
            ledger = root / LEDGER_REL
            if ledger.is_file():
                ledger.unlink()
                print("grandfather: %s — no debt; ledger removed" % root.name)
            else:
                print("grandfather: %s — no debt; no ledger needed" % root.name)
            return 0
        # A file with old: lists is kept even with no gates: debt; the lists
        # are what keeps a rule's old findings from being errors.
        (root / LEDGER_REL).write_text(text, encoding="utf-8")
        print("grandfather: %s — %d entr%s (%s)" % (
            root.name, total, "y" if total == 1 else "ies",
            ", ".join("%s=%d" % (g, len(found[g])) for g in GATES if found[g])))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
