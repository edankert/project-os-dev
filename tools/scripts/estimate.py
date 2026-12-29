#!/usr/bin/env python3
"""Save when the person will be needed again (project-os-dev FEAT-0045).

One small JSON file per session in `.project-os/estimates/`, which the line
above the Claude Code prompt and the cockpit read. The format, and when an
agent saves, revises and finishes an estimate, are in
tools/instructions/ESTIMATES.md.

Usage:
  estimate.py --minutes 25 --range 15-40 [--item ID] [--may-need TEXT]
  estimate.py --finish     close the open estimate and add its history line
  estimate.py --segment    "back ~14:40" for a status line, or nothing
  estimate.py --show       print the saved estimate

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


def stamp(seconds):
    return time.strftime(TIME, time.gmtime(seconds))


def parse_time(text):
    try:
        return calendar.timegm(time.strptime(text, TIME))
    except (TypeError, ValueError):
        return None


def clock(text):
    """A saved UTC time as the person's local clock shows it."""
    return time.strftime("%H:%M", time.localtime(parse_time(text)))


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


def sentence(data):
    text = "I expect to need you again at about %s, between %s and %s" % (
        clock(data["back"]), clock(data["earliest"]), clock(data["latest"]))
    if data.get("may_need"):
        text += "; what might need you sooner: %s" % data["may_need"].rstrip(".")
    return text + "."


def finish(path, data, now):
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
    }
    with open(path.parent / "history.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")


def segment(data, now):
    if data is None or data.get("finished") is not None:
        return ""
    if now > parse_time(data["latest"]):
        return "later than expected, was %s" % clock(data["back"])
    return "back ~%s" % clock(data["back"])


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
    ap.add_argument("--segment", action="store_true")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--session", help="default: CLAUDE_CODE_SESSION_ID")
    ap.add_argument("--repo-root")
    args = ap.parse_args(argv)

    saving = args.minutes is not None or args.range is not None
    if sum((saving, args.finish, args.segment, args.show)) != 1:
        ap.error("give one of --minutes with --range, --finish, --segment or --show")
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
        print(sentence(data))
    elif args.finish:
        if old is not None and old.get("finished") is None:
            prepare(root)
            finish(path, old, now)
    elif args.segment:
        text = segment(old, now)
        if text:
            print(text)
    elif old is not None:
        print(json.dumps(old, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
