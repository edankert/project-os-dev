#!/usr/bin/env bash
# estimate.py: when the person is needed again (project-os-dev FEAT-0045,
# TASK-0239; tools/instructions/ESTIMATES.md). It saves, revises and finishes
# one file per session, appends one history line per finished estimate, and
# prints the status-line segment. Fixtures live under a tempdir, never this
# repo. Exit 0 = every assertion holds.
set -uo pipefail
export PYTHONDONTWRITEBYTECODE=1
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cat > "$TMP/t.py" <<'PY'
import calendar, json, os, subprocess, sys, time
from pathlib import Path

script, tmp = sys.argv[1], Path(sys.argv[2])
n = failures = 0

def check(name, ok, detail=""):
    global n, failures
    n += 1
    if not ok:
        failures += 1
        print("  FAIL %s %s" % (name, detail))

def repo(name):
    r = tmp / name
    r.mkdir()
    (r / "SNAPSHOT.yaml").write_text("version: 1\n")
    return r.resolve()

# A fixed zone 5h45m east of UTC, so local and UTC clock times never agree.
BASE = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_SESSION_ID", "CLAUDE_PROJECT_DIR")}
BASE["TZ"] = "XXX-05:45"
os.environ["TZ"] = BASE["TZ"]
time.tzset()

def run(r, *args, session="s1", env=None, root=True, cwd=None):
    e = dict(BASE, **(env or {}))
    if session is not None:
        e["CLAUDE_CODE_SESSION_ID"] = session
    argv = [sys.executable, script, *args] + (["--repo-root", str(r)] if root else [])
    return subprocess.run(argv, capture_output=True, text=True, env=e, cwd=str(cwd or r))

def path(r, session="s1"):
    return r / ".project-os" / "estimates" / (session + ".json")

def read(r, session="s1"):
    return json.loads(path(r, session).read_text())

def history(r):
    p = r / ".project-os" / "estimates" / "history.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []

def secs(t):
    return calendar.timegm(time.strptime(t, "%Y-%m-%dT%H:%M:%SZ"))

def clock(t, named=False):
    then = time.localtime(secs(t))
    return time.strftime("%H:%M" if then[:3] == time.localtime()[:3] and not named else "%a %H:%M", then)

def iso(seconds):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(seconds))

def at(r, **offsets):
    """Set saved times to now plus so many seconds."""
    d = read(r)
    for k, v in offsets.items():
        d[k] = iso(int(time.time()) + v)
    path(r).write_text(json.dumps(d))
    return d

def age(r, seconds, session="s1"):
    """Move every time in the saved file `seconds` into the past."""
    d = read(r, session)
    f = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(secs(t) - seconds))
    for k in ("started", "updated", "back", "earliest", "latest"):
        d[k] = f(d[k])
    path(r, session).write_text(json.dumps(d))

# -- saving -------------------------------------------------------------------
r = repo("save")
p = run(r, "--minutes", "25", "--range", "15-40", "--item", "TASK-0239", "--may-need", "a permission for the push.")
check("save: exit 0", p.returncode == 0, p.stderr)
d = read(r)
check("save: the contract's keys", set(d) >= {"format", "version", "session", "item", "started", "updated", "back", "earliest", "latest", "may_need", "finished", "revisions"}, d)
check("save: format and version", (d["format"], d["version"], d["session"]) == ("project-os/estimate", 1, "s1"), d)
check("save: item, may_need, finished, revisions", (d["item"], d["may_need"], d["finished"], d["revisions"]) == ("TASK-0239", "a permission for the push.", None, []), d)
check("save: times are UTC with Z, counted from now", [secs(d[k]) - secs(d["started"]) for k in ("back", "earliest", "latest")] == [1500, 900, 2400] and abs(secs(d["started"]) - time.time()) < 60, d)
want = "I expect to need you again at about %s, between %s and %s; what might need you sooner: a permission for the push.\n" % (clock(d["back"]), clock(d["earliest"]), clock(d["latest"]))
check("save: one sentence with local clock times", p.stdout == want, repr(p.stdout))
check("save: .project-os ignores itself", (r / ".project-os/.gitignore").read_text().splitlines()[-1] == "*")
check("save: no temporary file is left", not list((r / ".project-os").rglob("*.tmp")))

# -- revising -----------------------------------------------------------------
age(r, 600)
started = read(r)["started"]
inode = path(r).stat().st_ino
p = run(r, "--minutes", "30", "--range", "20-45")
d = read(r)
check("revise: the file is replaced by a rename, not rewritten in place", path(r).stat().st_ino != inode)
check("revise: keeps started", d["started"] == started, d)
check("revise: adds one revision equal to the new times", len(d["revisions"]) == 1 and all(d["revisions"][0][k] == d[k] for k in ("back", "earliest", "latest")) and d["revisions"][0]["at"] == d["updated"], d)
check("revise: keeps item and may_need left out", (d["item"], d["may_need"]) == ("TASK-0239", "a permission for the push."), d)
run(r, "--minutes", "30", "--range", "20-45", "--may-need", "", "--item", "")
d = read(r)
check("revise: an empty value clears", (d["item"], d["may_need"], len(d["revisions"])) == (None, None, 2), d)

# -- segment and show ---------------------------------------------------------
p = run(r, "--segment")
check("segment: back ~ the local time", p.stdout == "back ~%s\n" % clock(d["back"]), repr(p.stdout))
p = run(r, "--show")
check("show: prints the estimate", json.loads(p.stdout or "{}") == d, p.stdout)
age(r, 46 * 60)
late = read(r)
p = run(r, "--segment")
check("segment: past latest says how far over the expected time", p.stdout == "16 min over, was %s\n" % clock(late["back"]), repr(p.stdout))

# -- finishing ----------------------------------------------------------------
first_back = None
p = run(r, "--finish")
d = read(r)
check("finish: sets finished", p.returncode == 0 and d["finished"] is not None and d["finished"] == d["updated"], d)
h = history(r)
check("finish: one history line", len(h) == 1, h)
if h:
    l = h[0]
    check("finish: the history keys", set(l) == {"session", "item", "started", "finished", "minutes", "first", "last", "revisions", "waited", "stopped", "model"}, l)
    check("finish: unwatched and not stopped", (l["waited"], l["stopped"], l["model"]) == (None, False, None), l)
    check("finish: actual minutes and revision count", abs(l["minutes"] - (secs(l["finished"]) - secs(l["started"])) / 60) < 0.2 and l["minutes"] >= 55 and l["revisions"] == 2, l)
    check("finish: first is the first estimate, last the current one", secs(l["first"]["back"]) != secs(l["last"]["back"]) and l["last"] == {k: d[k] for k in ("back", "earliest", "latest")} and set(l["first"]) == {"back", "earliest", "latest"}, l)
    check("finish: first back is 25 minutes after the first save", abs(secs(l["first"]["back"]) - secs(started) - 600 - 1500) < 60, l)
before = path(r).read_text()
run(r, "--finish")
check("finish: a second run appends nothing and changes nothing", len(history(r)) == 1 and path(r).read_text() == before)
check("segment: nothing once finished", run(r, "--segment").stdout == "")

# -- the segment never shows a time that has passed ----------------------------
r = repo("words")
run(r, "--minutes", "25", "--range", "15-40")
def words(**offsets):
    d = at(r, **offsets)
    return run(r, "--segment").stdout.rstrip("\n"), d
out, d = words(back=60, latest=600)
check("words: before the expected time", out == "back ~%s" % clock(d["back"]), out)
out, d = words(back=-60, latest=600)
check("words: between the expected and the latest time", out == "any moment, by %s" % clock(d["latest"]), out)
for name, ago, want in [("a moment past", 20, "1 min"), ("twelve minutes", 12 * 60 + 5, "12 min"), ("an hour", 3600 + 5, "1 h"), ("an hour and a bit", 80 * 60 + 5, "1 h 20 min"), ("just short of two hours", 119 * 60 + 5, "1 h 59 min")]:
    out, d = words(back=-ago, latest=-10)
    check("words: over, %s" % name, out == "%s over, was %s" % (want, clock(d["back"])), out)
out, d = words(back=-7205, latest=-10)
check("words: two hours over stops counting and always names the day", out == "overdue, was %s" % clock(d["back"], True), out)
out, d = words(back=86400, latest=90000)
check("words: an expected time on another day names the day", out == "back ~%s" % clock(d["back"]) and len(out.split()) == 3, out)
out, d = words(back=-60, latest=86400)
check("words: a latest time on another day names the day", out == "any moment, by %s" % clock(d["latest"]) and len(out.split()) == 5, out)
p = run(r, "--minutes", "2880", "--range", "2880-2880")
check("words: the saved sentence names the day too", p.stdout.count(time.strftime("%a ", time.localtime(time.time() + 2880 * 60))) == 3, p.stdout)

# -- the history: waiting, stopped and the model ------------------------------
def job(name, watch=None, *finish_args):
    """A job started ten minutes ago, watched or not, then finished."""
    r = repo(name)
    run(r, "--minutes", "5", "--range", "3-9")
    at(r, started=-600)
    now = int(time.time())
    if watch is not None:
        since, waits, model = watch
        args = ["--watch", str(now + since)]
        if waits:
            args += ["--waits", ",".join("%d-%d" % (now + a, now + b) for a, b in waits)]
        if model:
            args += ["--model", model]
        p = run(r, *args)
        check("%s: --watch is quiet" % name, p.returncode == 0 and p.stdout == p.stderr == "", p.stdout + p.stderr)
    run(r, "--finish", *finish_args)
    return r, history(r)[0]

# Inside the job: 60 of the first wait's 160 seconds, all 120 of the second, and
# 30 of the third, which ends after the finish.
r, l = job("waited", (-800, [(-700, -540), (-300, -180), (-30, 600)], "claude-opus-5-6"))
check("waited: the minutes of waiting inside the job", l["waited"] == 3.5, l)
check("waited: minutes is still the whole time", 9.9 <= l["minutes"] <= 10.2, l)
check("model: from the watch", l["model"] == "claude-opus-5-6", l)
check("stopped: false for a job that ran to its end", l["stopped"] is False, l)
check("watch: not a .json file, so a reader of estimates never meets it", sorted(f.name for f in (r / ".project-os/estimates").iterdir()) == ["history.jsonl", "s1.json", "s1.watch"])
_, l = job("no-wait", (-800, [], None))
check("waited: watched with no wait is 0", l["waited"] == 0 and l["waited"] is not None and l["model"] is None, l)
_, l = job("unwatched")
check("waited: null when nobody watched", l["waited"] is None, l)
_, l = job("late-watch", (-300, [(-200, -100)], None))
check("waited: null when the watching began after the job", l["waited"] is None, l)
_, l = job("stopped", (-800, [], "a"), "--stopped", "--model", "b")
check("stopped: marked", l["stopped"] is True, l)
check("model: the one given at the finish beats the watch's", l["model"] == "b", l)
_, l = job("model-only", None, "--model", "b")
check("model: given at the finish with no watch", l["model"] == "b", l)
r = repo("bad-watch")
run(r, "--minutes", "5", "--range", "3-9")
(r / ".project-os/estimates/s1.watch").write_text("{")
run(r, "--finish")
check("waited: null for a damaged watch file", history(r)[0]["waited"] is None and history(r)[0]["model"] is None, history(r))
p = run(repo("bad-waits"), "--watch", "1", "--waits", "soon")
check("usage: waits that are not pairs are refused", p.returncode == 2, p.stderr)
r = repo("watch-tree")
(r / ".git").write_text("gitdir: /x/main/.git/worktrees/tree\n")
run(r, "--watch", "1")
check("worktree: --watch writes nothing", not (r / ".project-os").exists())
r = tmp.resolve() / "save"

# -- a new estimate after a finished one --------------------------------------
run(r, "--minutes", "5", "--range", "3-9")
d = read(r)
check("after finish: starts fresh", d["finished"] is None and d["revisions"] == [] and d["item"] is None and abs(secs(d["started"]) - time.time()) < 60, d)

# -- the session --------------------------------------------------------------
r = repo("session")
p = run(r, "--minutes", "5", "--range", "3-9", session=None)
check("no session: says so and writes nothing", p.returncode != 0 and "no session id" in p.stderr and not (r / ".project-os").exists(), p.stderr)
run(r, "--minutes", "5", "--range", "3-9", "--session", "given", session=None)
check("--session names the file", path(r, "given").exists())
run(r, "--minutes", "5", "--range", "3-9", session="../../evil id")
check("the session id is made safe", path(r, ".._.._evil_id").exists() and read(r, ".._.._evil_id")["session"] == ".._.._evil_id" and not list(tmp.glob("evil*")))
check("segment for another session: nothing", run(r, "--segment", session="other").stdout == "")
check("finish with no estimate: quiet, writes nothing", run(repo("empty"), "--finish").returncode == 0 and not (tmp / "empty/.project-os").exists())

# -- bad input ----------------------------------------------------------------
for name, args in [("no range", ["--minutes", "5"]), ("no minutes", ["--range", "3-9"]), ("minutes outside the range", ["--minutes", "20", "--range", "3-9"]), ("a range that is not one", ["--minutes", "5", "--range", "soon"]), ("two actions", ["--finish", "--segment"])]:
    r2 = repo("bad-" + name.replace(" ", "-"))
    p = run(r2, *args)
    check("usage: %s is refused" % name, p.returncode == 2 and not (r2 / ".project-os").exists(), p.stdout + p.stderr)

# -- an unknown version and a damaged file ------------------------------------
r = repo("odd")
run(r, "--minutes", "5", "--range", "3-9")
good = read(r)
for name, text in [("unknown version", json.dumps(dict(good, version=2))), ("damaged file", '{"version": 1, '), ("a time that is not one", json.dumps(dict(good, latest="soon")))]:
    path(r).write_text(text)
    for flag in ("--segment", "--show", "--finish"):
        p = run(r, flag)
        check("%s: %s shows nothing" % (name, flag), p.returncode == 0 and p.stdout == "" and p.stderr == "", p.stdout + p.stderr)
    check("%s: --finish leaves the file and the history alone" % name, path(r).read_text() == text and history(r) == [])
    run(r, "--minutes", "5", "--range", "3-9")
    check("%s: saving starts a fresh estimate" % name, read(r)["version"] == 1 and read(r)["revisions"] == [])
path(r).write_text(json.dumps(dict(good, extra=1)))
check("an unknown key is ignored", run(r, "--segment").stdout.startswith("back ~"))

# -- which repo ---------------------------------------------------------------
r = repo("where")
(r / "sub").mkdir()
run(r, "--minutes", "5", "--range", "3-9", root=False, cwd=r / "sub")
check("no --repo-root: the folder above with SNAPSHOT.yaml", path(r).exists())
other = repo("elsewhere")
run(r, "--minutes", "5", "--range", "3-9", root=False, cwd=other, env={"CLAUDE_PROJECT_DIR": str(r)}, session="s2")
check("CLAUDE_PROJECT_DIR beats the current folder", path(r, "s2").exists() and not (other / ".project-os").exists())

# -- a second git worktree shows no estimate ----------------------------------
r = repo("tree")
(r / ".git").write_text("gitdir: /x/main/.git/worktrees/tree\n")
p = run(r, "--minutes", "5", "--range", "3-9")
check("worktree: saves nothing and says so", p.returncode == 0 and "second git worktree" in p.stdout and not (r / ".project-os").exists(), p.stdout + p.stderr)
check("worktree: segment is empty", run(r, "--segment").stdout == "")
(r / ".git").write_text("gitdir: ../.git/modules/sub\n")
run(r, "--minutes", "5", "--range", "3-9")
check("a submodule, whose .git is also a file, is not a worktree", path(r).exists())

print("test-estimate: %d assertions, %d failure(s)" % (n, failures))
sys.exit(1 if failures else 0)
PY
python3 "$TMP/t.py" "$ROOT/tools/scripts/estimate.py" "$TMP"
