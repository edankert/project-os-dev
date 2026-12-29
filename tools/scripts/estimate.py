#!/usr/bin/env python3
"""Save when the person will be needed again (project-os-dev FEAT-0045).

One small JSON file per session in `.project-os/estimates/`, which the line
above the Claude Code prompt and the cockpit read. The format, and when an
agent saves, revises and finishes an estimate, are in
tools/instructions/ESTIMATES.md.

Usage:
  estimate.py --minutes 25 --range 15-40 [--item ID] [--may-need TEXT]
  estimate.py --finish [--stopped] [--model M]
                           close the open estimate and add its history line
  estimate.py --segment    "back ~14:40" for a status line, or nothing
  estimate.py --show       print the saved estimate
  estimate.py --remind helper|task
                           for the hook estimate-reminder.sh: the reminder to
                           revise an open estimate, or nothing
  estimate.py --watch SINCE [--waits FROM-TO,...] [--model M]
                           the plugin's record of the waits for the person

The session is --session, else CLAUDE_CODE_SESSION_ID. The repo is
--repo-root, else CLAUDE_PROJECT_DIR, else the nearest folder at or above the
current one that holds SNAPSHOT.yaml or .project-os/. A linked git worktree
gets no estimate.
"""

from __future__ import annotations

import argparse
import calendar
import json
import os
import re
import sys
import time
from pathlib import Path

FORMAT = "project-os/estimate"
VERSION = 1
TIME = "%Y-%m-%dT%H:%M:%SZ"
TIMES = ("started", "updated", "back", "earliest", "latest")
# So far past the expected time, the segment stops counting the minutes.
OVERDUE_MINUTES = 120
# The reminder is quiet for this long after a save and after it last spoke.
QUIET_SECONDS = 120
FINISHED_PART = {"helper": "A helper finished.", "task": "A task is done."}


def stamp(seconds):
    return time.strftime(TIME, time.gmtime(seconds))


def parse_time(text):
    try:
        return calendar.timegm(time.strptime(text, TIME))
    except (TypeError, ValueError):
        return None


def clock(text, now, named=False):
    """A saved UTC time as the person's local clock shows it, with the day's
    name when it is not today's, or when `named`."""
    then = time.localtime(parse_time(text))
    today = then[:3] == time.localtime(now)[:3]
    return time.strftime("%H:%M" if today and not named else "%a %H:%M", then)


def safe_id(session):
    """The session id as a file name. handover-reminder.sh makes the same one."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", session)[:120]


def find_root(start):
    p = Path(start).resolve()
    for d in (p, *p.parents):
        if (d / "SNAPSHOT.yaml").is_file() or (d / ".project-os").is_dir():
            return d
    return p


def linked_worktree(root):
    """Whether `root` is in a second git worktree: there `.git` is a file that
    points into the first one's `.git/worktrees/`."""
    for d in (root, *root.parents):
        git = d / ".git"
        if git.is_dir():
            return False
        if git.is_file():
            try:
                return "/worktrees/" in git.read_text(encoding="utf-8")
            except (OSError, ValueError):
                return False
    return False


def load(path):
    """The saved estimate, or None when there is none to show: no file, a
    damaged one, or a version this script does not know."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return None
    if any(parse_time(data.get(key)) is None for key in TIMES):
        return None
    if not isinstance(data.get("revisions"), list):
        return None
    return data


def prepare(root):
    """`.project-os/estimates/`, and the .gitignore that keeps `.project-os/`
    out of git."""
    d = root / ".project-os"
    d.mkdir(exist_ok=True)
    ignore = d / ".gitignore"
    if not ignore.exists():
        write_atomic(ignore, "# Runtime state from project-os scripts (tools/instructions/ESTIMATES.md); never committed.\n*\n")
    out = d / "estimates"
    out.mkdir(exist_ok=True)
    return out


def write_atomic(path, text):
    tmp = path.with_name(".%s.%d.tmp" % (path.name, os.getpid()))
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, path)


def write(path, data):
    write_atomic(path, json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def save(path, old, session, minutes, low, high, item, may_need, now):
    """The estimate to write: a revision of `old` while it is open, else new."""
    if old is None or old.get("finished") is not None:
        old = None
    data = dict(old) if old else {
        "format": FORMAT, "version": VERSION, "session": session,
        "item": None, "started": stamp(now), "may_need": None,
        "finished": None, "revisions": [],
    }
    times = {"back": stamp(now + minutes * 60), "earliest": stamp(now + low * 60),
             "latest": stamp(now + high * 60)}
    if not old:
        data["first"] = times
    else:
        data["revisions"] = old["revisions"] + [{"at": stamp(now), **times}]
    data.update(times)
    data["updated"] = stamp(now)
    # An option left out keeps what was saved; an empty one clears it.
    if item is not None:
        data["item"] = item.strip() or None
    if may_need is not None:
        data["may_need"] = " ".join(may_need.split()) or None
    write(path, data)
    return data


def sentence(data, now):
    text = "I expect to need you again at about %s, between %s and %s" % tuple(
        clock(data[key], now) for key in ("back", "earliest", "latest"))
    if data.get("may_need"):
        text += "; what might need you sooner: %s" % data["may_need"].rstrip(".")
    return text + "."


def read_watch(path):
    """What the project-os plugin saw of this session, or None."""
    try:
        data = json.loads(path.with_suffix(".watch").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("since"), int):
        return None
    return data


def waited(watch, started, now):
    """The minutes of the job spent waiting for the person, or None when nobody
    watched the whole of it: a 0 must mean that there was no wait."""
    if watch is None or watch["since"] > started:
        return None
    seconds = sum(max(0, min(to, now) - max(frm, started)) for frm, to in watch.get("waits", []))
    return round(seconds / 60, 1)


def finish(path, data, now, stopped=False, model=None):
    watch = read_watch(path)
    data["finished"] = data["updated"] = stamp(now)
    write(path, data)
    revisions = data["revisions"]
    current = {k: data[k] for k in ("back", "earliest", "latest")}
    # The contract's revisions hold later estimates only, so the first one is
    # kept in a key of its own, which readers ignore.
    first = data.get("first") or current
    line = {
        "session": data.get("session"), "item": data.get("item"),
        "started": data["started"], "finished": data["finished"],
        "minutes": round((now - parse_time(data["started"])) / 60, 1),
        "first": {k: first[k] for k in ("back", "earliest", "latest")},
        "last": current,
        "revisions": len(revisions),
        "waited": waited(watch, parse_time(data["started"]), now),
        "stopped": stopped,
        "model": model or (watch or {}).get("model") or None,
    }
    with open(path.parent / "history.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")


def segment(data, now):
    if data is None or data.get("finished") is not None:
        return ""
    if now <= parse_time(data["back"]):
        return "back ~%s" % clock(data["back"], now)
    if now <= parse_time(data["latest"]):
        return "any moment, by %s" % clock(data["latest"], now)
    over = max(1, (now - parse_time(data["back"])) // 60)
    if over >= OVERDUE_MINUTES:
        # A text that stays true unread, so that readers can stop re-reading.
        return "overdue, was %s" % clock(data["back"], now, named=True)
    return "%s over, was %s" % (duration(over), clock(data["back"], now))


def reminder(path, data, now, part):
    """The sentence that asks the agent to revise its open estimate, or "".
    It records when it spoke beside the estimate, so that helpers finishing
    seconds apart are answered once, also when the agent saved nothing."""
    if data is None or data.get("finished") is not None:
        return ""
    if now - parse_time(data["updated"]) < QUIET_SECONDS:
        return ""
    said = path.with_suffix(".reminded")
    try:
        if 0 <= now - int(said.read_text(encoding="utf-8")) < QUIET_SECONDS:
            return ""
    except (OSError, ValueError):
        pass
    write_atomic(said, "%d\n" % now)
    back, earliest, latest = (clock(data[key], now) for key in ("back", "earliest", "latest"))
    saved = "back ~%s (%s–%s)" % (back, earliest, latest)
    age = duration((now - parse_time(data["updated"])) // 60)
    command = "python3 tools/scripts/estimate.py --minutes N --range LO-HI"
    if now > parse_time(data["latest"]):
        return ("%s The saved time, %s, has passed; it was last set %s ago. Save a new one with %s, "
                "and tell the user." % (FINISHED_PART[part], saved, age, command))
    return ("%s The saved time is %s, last set %s ago. Revise it with %s, or say that it still holds."
            % (FINISHED_PART[part], saved, age, command))


def duration(minutes):
    hours, rest = divmod(minutes, 60)
    if not hours:
        return "%d min" % rest
    return "%d h %d min" % (hours, rest) if rest else "%d h" % hours


def parse_waits(text):
    if not re.fullmatch(r"\d+-\d+(,\d+-\d+)*", text):
        raise argparse.ArgumentTypeError("expected FROM-TO[,FROM-TO] in Unix seconds")
    return [[int(n) for n in pair.split("-")] for pair in text.split(",")]


def parse_range(text):
    m = re.fullmatch(r"(\d+)-(\d+)", text.strip())
    if not m:
        raise argparse.ArgumentTypeError("expected LOW-HIGH in minutes, such as 15-40")
    return int(m.group(1)), int(m.group(2))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Save when the person will be needed again.")
    ap.add_argument("--minutes", type=int, help="minutes until you are needed again")
    ap.add_argument("--range", type=parse_range, help="earliest-latest, in minutes")
    ap.add_argument("--item", help="the note being worked on, such as TASK-0239")
    ap.add_argument("--may-need", help="one short sentence: what might need them sooner")
    ap.add_argument("--finish", action="store_true")
    ap.add_argument("--stopped", action="store_true", help="with --finish: the person stopped the turn")
    ap.add_argument("--model", help="with --finish or --watch: the session's model")
    ap.add_argument("--watch", type=int, metavar="SINCE",
                    help="for the plugin: waits are seen since this Unix time")
    ap.add_argument("--waits", type=parse_waits, default=[], help="with --watch: FROM-TO,... in Unix seconds")
    ap.add_argument("--segment", action="store_true")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--remind", choices=sorted(FINISHED_PART), help="for the hook: what has just finished")
    ap.add_argument("--session", help="default: CLAUDE_CODE_SESSION_ID")
    ap.add_argument("--repo-root")
    args = ap.parse_args(argv)

    saving = args.minutes is not None or args.range is not None
    watching = args.watch is not None
    reminding = args.remind is not None
    if sum((saving, args.finish, args.segment, args.show, watching, reminding)) != 1:
        ap.error("give one of --minutes with --range, --finish, --segment, --show, --watch or --remind")
    if saving:
        if args.minutes is None or args.range is None:
            ap.error("--minutes and --range go together")
        low, high = args.range
        if not low <= args.minutes <= high:
            ap.error("--minutes must lie inside --range")

    session = safe_id(args.session or os.environ.get("CLAUDE_CODE_SESSION_ID") or "")
    if not session:
        print("estimate: no session id (CLAUDE_CODE_SESSION_ID or --session), so nothing was saved",
              file=sys.stderr)
        return 2
    root = Path(args.repo_root or os.environ.get("CLAUDE_PROJECT_DIR") or find_root(os.getcwd())).resolve()
    if linked_worktree(root):
        if saving:
            print("estimate: a second git worktree shows no estimate, so nothing was saved; "
                  "still tell the person when you expect to need them")
        return 0
    path = root / ".project-os" / "estimates" / (session + ".json")
    old = load(path)
    now = int(time.time())

    if saving:
        prepare(root)
        data = save(path, old, session, args.minutes, low, high, args.item, args.may_need, now)
        print(sentence(data, now))
    elif watching:
        prepare(root)
        write(path.with_suffix(".watch"), {"since": args.watch, "model": args.model, "waits": args.waits})
    elif args.finish:
        if old is not None and old.get("finished") is None:
            prepare(root)
            finish(path, old, now, args.stopped, args.model)
    elif reminding:
        text = reminder(path, old, now, args.remind)
        if text:
            print(text)
    elif args.segment:
        text = segment(old, now)
        if text:
            print(text)
    elif old is not None:
        print(json.dumps(old, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
