#!/usr/bin/env bash
# After a validator rule's date, a finding the repo already had warns and a new
# one is an error (project-os-dev TASK-0234). Fixture repos copied from this
# template, with issue notes that draw ISSUE-REPORTER (dated 2026-10-19). Every
# case sets the date itself; none reads the clock, except the hook case at the
# end, which only needs some rule's date to be in the past. Exit 0 = all hold.
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

python3 - "$REPO" "$TMP" <<'PYEOF'
import contextlib, datetime, importlib.util, io, shutil, sys
from pathlib import Path
REPO, TMP = Path(sys.argv[1]), Path(sys.argv[2])
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
vd = load("vd", REPO / "tools/scripts/validate-docs.py")
gf = load("gf", REPO / "tools/scripts/grandfather.py")
n = failures = 0
def check(desc, ok, detail=""):
    global n, failures
    n += 1; failures += not ok
    print("  %s %s%s" % ("ok  " if ok else "FAIL", desc, "" if ok else ": %s" % (detail,)))

def fixture(name):
    root = TMP / name
    root.mkdir()
    shutil.copy(REPO / "SNAPSHOT.yaml", root / "SNAPSHOT.yaml")
    shutil.copytree(REPO / "docs", root / "docs")
    (root / "tools").mkdir()
    shutil.copytree(REPO / "tools/instructions", root / "tools/instructions")
    shutil.copytree(REPO / "tools/skills", root / "tools/skills")
    shutil.copytree(REPO / "tools/scripts", root / "tools/scripts", ignore=shutil.ignore_patterns("__pycache__"))
    # ISS-0003 is fixed under a waiver that expired on 2026-10-15.
    snap = root / "SNAPSHOT.yaml"
    snap.write_text(snap.read_text(encoding="utf-8").replace("  issues: {}\n", (
        "  issues:\n    ISS-0003:\n      file: docs/issues/ISS-0003-w.md\n      title: \"w\"\n"
        "      status: fixed\n      owner: user:fixture\n"), 1), encoding="utf-8")
    (root / "docs/issues").mkdir(exist_ok=True)
    (root / "docs/issues/ISS-0003-w.md").write_text(
        '---\ntype: "[[issue]]"\nid: ISS-0003\ntitle: "w"\nstatus: fixed\nowner: user:fixture\n'
        'reported_by: agent\ncreated: 2026-09-01\nupdated: 2026-09-01\n'
        'verification_waiver: "fixture: nothing to test"\nwaiver_expires: 2026-10-15\n---\n\n# w\n', encoding="utf-8")
    issue(root, "ISS-0001")
    return root

def counted(root):
    """Counters and metrics that agree with the notes, so only the rule under test can fail the run."""
    snap = root / "SNAPSHOT.yaml"
    snap.write_text(snap.read_text(encoding="utf-8").replace("  ISS: 0\n", "  ISS: 9\n", 1), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        vd.fix_metrics(root)

def issue(root, nid):
    """An open issue with no reported_by: one ISSUE-REPORTER finding."""
    (root / ("docs/issues/%s-x.md" % nid)).write_text(
        '---\ntype: "[[issue]]"\nid: %s\ntitle: "x"\nstatus: open\nowner: user:fixture\n'
        'created: 2026-09-20\nupdated: 2026-09-20\n---\n\n# x\n' % nid, encoding="utf-8")
    counted(root)

def on(day):
    """A freshly loaded validator whose clock says day. Fresh, because a run
    leaves its caches at module level and the STATUS-TABLE check would read a
    second run's caches as unregistered tables."""
    v = load("vd_run", REPO / "tools/scripts/validate-docs.py")
    v._today = lambda: day
    return v

def run(root, day, release=False):
    """(exit code, output) of the validator run on the given day."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = on(day).main(["--repo-root", str(root)] + (["--release"] if release else []))
    return code, out.getvalue()

def record(root, day):
    return gf.record_old(root, on(day))

line = lambda out, level, code, nid: any(l.startswith(level) and ("[%s] %s " % (code, nid)) in l for l in out.splitlines())
BEFORE, AFTER = datetime.date(2026, 10, 1), datetime.date(2026, 11, 1)
ledger = lambda root: root / "tools/GRANDFATHERED.yaml"

# -- before any rule's date ------------------------------------------------------
root = fixture("before")
code, out = run(root, BEFORE)
check("before its date, ISSUE-REPORTER warns", line(out, "WARN", "ISSUE-REPORTER", "ISS-0001"), out[-400:])
check("and the run exits 0", code == 0, [l for l in out.splitlines() if l.startswith("ERROR")])
what, written = record(root, BEFORE)
check("with no rule past its date, --old writes no file", not ledger(root).exists() and not written, what)

# -- after the date, with no list yet ---------------------------------------------
root = fixture("after")
code, out = run(root, AFTER)
check("past its date with no old: list, the finding warns", line(out, "WARN", "ISSUE-REPORTER", "ISS-0001"), out[-400:])
check("and the run exits 0", code == 0, [l for l in out.splitlines() if l.startswith("ERROR")])
hint = [l for l in out.splitlines() if "grandfather.py --old" in l]
check("the run says the list is missing and how to write it", len(hint) == 1 and "ISSUE-REPORTER" in hint[0], out[-600:])
code, out = run(root, AFTER, release=True)
check("under --release, with no list, the finding is an error", line(out, "ERROR", "ISSUE-REPORTER", "ISS-0001") and code == 1, out[-400:])

# -- --old records the findings the repo has now -------------------------------------
what, written = record(root, AFTER)
check("--old works with no GRANDFATHERED.yaml and writes one", ledger(root).is_file(), what)
check("it writes a list for each rule past its date", set(written) == {"ISSUE-REPORTER", "REVIEW", "PLAN-STATE"}, written)
old = vd.load_old_findings(root)
check("ISS-0001 is recorded under ISSUE-REPORTER", old.get("ISSUE-REPORTER") == {"ISS-0001"}, old)
check("a rule with no findings gets an empty list", old.get("REVIEW") == set(), old)
check("a rule before its date gets no list", "ISSUE-QUESTION" not in old, sorted(old))
check("the header describes both sections", "gates: lists" in ledger(root).read_text() and "old: lists" in ledger(root).read_text())
code, out = run(root, AFTER)
check("after --old, the recorded finding warns", line(out, "WARN", "ISSUE-REPORTER", "ISS-0001"), out[-400:])
check("and the run exits 0", code == 0, [l for l in out.splitlines() if l.startswith("ERROR")])
check("and no longer says a list is missing", "grandfather.py --old" not in out, out[-400:])

# -- a new finding --------------------------------------------------------------------
issue(root, "ISS-0002")
code, out = run(root, AFTER)
check("a finding that appeared after the list was written is an error", line(out, "ERROR", "ISSUE-REPORTER", "ISS-0002"), out[-400:])
check("and the run exits non-zero", code == 1, out[-400:])
check("the recorded finding still warns", line(out, "WARN", "ISSUE-REPORTER", "ISS-0001"), out[-400:])
before = ledger(root).read_bytes()
what, written = record(root, AFTER)
check("--old does not add to a list that exists", ledger(root).read_bytes() == before and not written, what)

# -- the release check ----------------------------------------------------------------
code, out = run(root, AFTER, release=True)
check("under --release the recorded finding is an error", line(out, "ERROR", "ISSUE-REPORTER", "ISS-0001"), out[-400:])
check("and the run exits non-zero", code == 1)

# -- gates: is a warning everywhere ---------------------------------------------------
text = ledger(root).read_text(encoding="utf-8")
ledger(root).write_text(text.replace("gates: {}\n", 'gates:\n  ISSUE-REPORTER:\n    # fixture\n    ISS-0001: "x"\n'), encoding="utf-8")
code, out = run(root, AFTER, release=True)
check("a gates: entry warns under --release", line(out, "WARN", "ISSUE-REPORTER", "ISS-0001"), out[-400:])
code, out = run(root, AFTER)
check("and at a commit", line(out, "WARN", "ISSUE-REPORTER", "ISS-0001"), out[-400:])

# -- an expired waiver ----------------------------------------------------------------
check("an expired waiver warns outside --release", line(out, "WARN", "WAIVER", "ISS-0003"), [l for l in out.splitlines() if "ISS-0003" in l])
code, out = run(root, AFTER, release=True)
check("and is an error under --release", line(out, "ERROR", "WAIVER", "ISS-0003"), [l for l in out.splitlines() if "ISS-0003" in l])

# -- an existing file keeps its gates: -------------------------------------------------
root = fixture("existing")
gates = ("# a header from an older grandfather.py\nversion: 1\ncutover: \"2026-07-25\"\ncount: 1\ngates:\n"
         "  VERIFY:\n    # a hand-written comment\n    FEAT-0009: \"debt\"\n")
ledger(root).parent.mkdir(exist_ok=True); ledger(root).write_text(gates, encoding="utf-8")
what, written = record(root, AFTER)
text = ledger(root).read_text(encoding="utf-8")
check("--old leaves gates: byte for byte", text.startswith(gates), text[:300])
check("and adds old: after it, with a comment saying what it is", "\nold:\n  # The findings this repo already had" in text, text[-500:])
check("the validator still reads gates:", vd.load_grandfathered(root).get("VERIFY") == {"FEAT-0009"})
check("and reads old:", vd.load_old_findings(root).get("ISSUE-REPORTER") == {"ISS-0001"})
# A list added later goes at the end of the section, and the hand-made lines stay.
text = text.replace("  ISSUE-REPORTER:\n", "  ISSUE-REPORTER:\n    # cleared ISS-0005 by hand\n")
ledger(root).write_text(text.replace("  REVIEW: []\n", ""), encoding="utf-8")
what, written = record(root, AFTER)
text2 = ledger(root).read_text(encoding="utf-8")
check("--old adds only the missing list", written == ["REVIEW"] and "# cleared ISS-0005 by hand" in text2, (written, text2[-400:]))
check("and the file still parses with both sections", vd.load_old_findings(root).get("REVIEW") == set()
      and vd.load_old_findings(root).get("ISSUE-REPORTER") == {"ISS-0001"})

# -- --write keeps old: -----------------------------------------------------------------
(root / "tools/scripts").mkdir(exist_ok=True)
shutil.copy(REPO / "tools/scripts/validate-docs.py", root / "tools/scripts/validate-docs.py")
with contextlib.redirect_stdout(io.StringIO()):
    gf.main(["--repo-root", str(root), "--write", "--refresh"])
check("grandfather.py --write keeps the old: lists", vd.load_old_findings(root).get("ISSUE-REPORTER") == {"ISS-0001"},
      ledger(root).read_text()[-400:] if ledger(root).exists() else "no file")

# -- keys --------------------------------------------------------------------------------
keys = ["ISS-0001", "docs/a b.md: ../x.md", 'area "quoted"', "it's", "back\\slash", "a # b"]
text = "old:\n  X:\n" + "".join("    - %s\n" % gf.yaml_string(k) for k in keys)
p = TMP / "keys"; (p / "tools").mkdir(parents=True); (p / "tools/GRANDFATHERED.yaml").write_text(text, encoding="utf-8")
check("every key reads back unchanged", set(keys) <= vd.load_old_findings(p)["X"], vd.load_old_findings(p))
real_load = vd.load_yaml; vd.load_yaml = vd.parse_yaml_subset
try:
    check("and reads back unchanged without PyYAML", set(keys) <= vd.load_old_findings(p)["X"], vd.load_old_findings(p))
finally:
    vd.load_yaml = real_load

# -- a finding with several keys -----------------------------------------------------------
def emit(keys_listed, key, day):
    real = vd._today; vd._today = lambda: day
    try:
        r = vd.Report(); r.old = {"INDEX-COVERAGE": set(keys_listed)}
        vd.promotion_emit(r, "INDEX-COVERAGE", {}, "docs/INDEX.md", key=key)("INDEX-COVERAGE", "x")
        return "error" if r.errors else "warn"
    finally:
        vd._today = real
LATE = datetime.date(2027, 1, 1)
check("a finding whose keys are all listed warns", emit({"i: a", "i: b"}, ["i: a", "i: b"], LATE) == "warn")
check("one more key makes it new, an error", emit({"i: a", "i: b"}, ["i: a", "i: b", "i: c"], LATE) == "error")
check("an empty list makes every finding an error", emit(set(), ["i: a"], LATE) == "error")
check("before the date it warns, listed or not", emit(set(), ["i: a"], AFTER) == "warn")

print("test-old-findings: %d assertions, %d failed" % (n, failures))
sys.exit(1 if failures else 0)
PYEOF
unit=$?

# -- the pre-commit hook records the lists and stages the file --------------------------
R="$TMP/hook"; mkdir -p "$R/tools/scripts" "$R/docs/tests"
printf 'version: 1\n' > "$R/SNAPSHOT.yaml"
cp "$HERE/validate-docs.py" "$HERE/grandfather.py" "$R/tools/scripts/"
printf '#!/usr/bin/env bash\nexit 0\n' > "$R/tools/scripts/validate-docs.sh"   # stands in for the hook's own check
(cd "$R" && git init -q && git add . && git -c user.email=t@t -c user.name=t commit -q -m init --no-verify)
hook=0
out="$(cd "$R" && bash "$HERE/hooks/pre-commit" 2>&1)"; code=$?
staged="$(cd "$R" && git diff --cached --name-only)"
if [[ $code -eq 0 && "$staged" == *tools/GRANDFATHERED.yaml* ]]; then echo "  ok   the pre-commit hook writes the old: lists and stages the file"
else echo "  FAIL the pre-commit hook writes the old: lists and stages the file: $code $staged $out"; hook=$((hook + 1)); fi
if grep -q "pre-commit: wrote tools/GRANDFATHERED.yaml" <<<"$out"; then echo "  ok   and says so"
else echo "  FAIL and says so: $out"; hook=$((hook + 1)); fi
(cd "$R" && git -c user.email=t@t -c user.name=t commit -q -m lists --no-verify)
out="$(cd "$R" && bash "$HERE/hooks/pre-commit" 2>&1)"; code=$?
if [[ $code -eq 0 && -z "$(cd "$R" && git status --porcelain)" && "$out" != *GRANDFATHERED* ]]; then echo "  ok   the next commit changes nothing"
else echo "  FAIL the next commit changes nothing: $code $(cd "$R" && git status --porcelain) $out"; hook=$((hook + 1)); fi
echo "test-old-findings: the hook, 3 assertions, $hook failed"
[[ $unit -eq 0 && $hook -eq 0 ]]
