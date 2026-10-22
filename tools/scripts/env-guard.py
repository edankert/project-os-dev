#!/usr/bin/env python3
"""Run a test command, and exit 75 when it failed because its tools were broken.

`run-tests.py` counts exit 75 (EX_TEMPFAIL) as unrunnable: the environment was
not usable, so no test ran and there is no verdict (project-os-dev TASK-0219).
A test command cannot always tell that itself. `xcodebuild test` exits 65 both
when a test fails and when the simulator killed the app before the test runner
connected, which is how your-trainer's TST-0022 refused a push on 2026-10-22
with nothing wrong in the code. This wrapper reads the output as it passes
through, and turns a failure into 75 only when the output matched a pattern
naming a tool failure that happens before any test runs.

    python3 tools/scripts/env-guard.py --preset xcodebuild -- xcodebuild test -scheme App ...
    python3 tools/scripts/env-guard.py --preset android-device -- ./gradlew connectedDebugAndroidTest
    python3 tools/scripts/env-guard.py --match 'license server unreachable' -- ./run-suite.sh

The command's output passes through unchanged and as it arrives. Its exit code
passes through unchanged when it passed, or failed for any other reason. A
pattern must never match a test's own failure: if it did, a real failure would
reach CI without the pre-push run seeing it (project-os-dev RISK-0009).

Usage: env-guard.py [--preset NAME]... [--match REGEX]... [--list] -- COMMAND [ARG...]
A single COMMAND argument containing spaces is run through the shell, so
`env-guard.py -- "cd ios && xcodebuild test ..."` works as a note's command does.
"""

from __future__ import annotations

import argparse
import os
import re
import signal
import subprocess
import sys

EXIT_ENVIRONMENT = 75

#: Output that means the tools failed before any test ran. Each pattern is
#: matched case-insensitively against one line at a time.
PRESETS = {
    "xcodebuild": [
        # The app or the test runner died before it connected to Xcode:
        # "Early unexpected exit, operation never finished bootstrapping",
        # "Test crashed with signal term before establishing connection".
        r"before establishing connection",
        r"operation never finished bootstrapping",
        r"Test runner exited before starting test execution",
        r"The test runner (failed to (launch|initialize|load)|timed out)",
        r"Failed to (launch|install) app on (the )?simulator",
        # The simulator itself.
        r"Unable to boot (the )?(device|Simulator)",
        r"Failed to boot (the )?(device|simulator)",
        r"CoreSimulatorService connection (became invalid|interrupted)",
        r"simctl.* (timed out|timeout)",
        r"Unable to find a destination matching the provided destination specifier",
    ],
    "android-device": [
        r"No connected devices!?",
        r"DeviceException: No (online )?devices",
        r"device (offline|unauthorized)",
        r"error: device '.*' not found",
        r"ShellCommandUnresponsiveException",
        r"INSTALL_FAILED_INSUFFICIENT_STORAGE",
        r"emulator: ERROR:",
        r"Timed out waiting for (the )?(device|emulator)",
    ],
}


def parse(argv):
    if "--" in argv:
        cut = argv.index("--")
        own, command = argv[:cut], argv[cut + 1:]
    else:
        own, command = argv, []
    ap = argparse.ArgumentParser(
        description="Run a test command; exit 75 when it failed because its tools were broken.",
        usage="env-guard.py [--preset NAME]... [--match REGEX]... [--list] -- COMMAND [ARG...]")
    ap.add_argument("--preset", action="append", default=[], choices=sorted(PRESETS),
                    help="a set of patterns for one tool")
    ap.add_argument("--match", action="append", default=[], metavar="REGEX",
                    help="one more pattern, matched against each output line")
    ap.add_argument("--list", action="store_true", help="print the patterns and exit")
    args = ap.parse_args(own)
    return ap, args, command


def main(argv=None):
    ap, args, command = parse(sys.argv[1:] if argv is None else argv)
    patterns = [p for name in args.preset for p in PRESETS[name]] + args.match
    if args.list:
        for name in sorted(PRESETS):
            print("%s:" % name)
            for p in PRESETS[name]:
                print("  %s" % p)
        return 0
    if not command:
        ap.error("no command after --")
    if not patterns:
        ap.error("name a --preset or a --match; without a pattern the wrapper changes nothing")
    try:
        matchers = [re.compile(p, re.I) for p in patterns]
    except re.error as exc:
        ap.error("a --match pattern does not compile: %s" % exc)

    shell = len(command) == 1 and " " in command[0]
    try:
        proc = subprocess.Popen(command[0] if shell else command, shell=shell,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except OSError as exc:
        print("env-guard: could not start %s: %s" % (command[0], exc), file=sys.stderr)
        return 127

    # Pass INT and TERM on, so the runner stopping this wrapper stops the
    # command too (the runner already kills the whole process group).
    def forward(signum, _frame):
        try:
            proc.send_signal(signum)
        except ProcessLookupError:
            pass
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, forward)

    matched = None
    out = sys.stdout.buffer
    for raw in iter(proc.stdout.readline, b""):
        out.write(raw)
        out.flush()
        if matched is None:
            line = raw.decode("utf-8", "replace")
            for m in matchers:
                if m.search(line):
                    matched = line.strip()
                    break
    code = proc.wait()
    if code != 0 and matched is not None:
        print("env-guard: the environment was not usable, so no verdict: %s" % matched[:200])
        return EXIT_ENVIRONMENT
    if code < 0:
        # Killed by a signal: report it the way a shell does.
        return 128 - code
    return code


if __name__ == "__main__":
    sys.exit(main())
