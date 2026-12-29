# Test runs and CI results you can watch

`run-tests.py` writes a progress file while it runs, and `ci-status.py` saves CI's latest runs. Both files sit in `.project-os/` at the repo root, and four readers show them: `test-status.py` in a terminal, `test-status.py --segment` on a status line, the project-os mod's line above the Claude Code prompt, and the cockpit's Tests page. This file defines both formats, once (project-os-dev FEAT-0042, REQ-0038, REQ-0039).

Neither file is a verdict. A test note's verdict is unchanged (ADR-0025): CI's exit code, or a manual test's `last_verified:`. The runner never writes to a note, and nothing reads these files to decide a status.

## Where the files are

```
.project-os/
  .gitignore              "*": nothing in this folder is ever committed
  runs/
    latest.json           the newest run, rewritten as it goes
    <run id>/run.json     the same content, kept for the five newest runs
    <run id>/logs/001.log one command's whole output, stdout and stderr together
    <run id>/progress/001.jsonl  the file PROJECT_OS_TEST_PROGRESS names for command 1
  ci/
    latest.json           the latest run of each workflow on the branch
```

The first script that creates `.project-os/` writes its `.gitignore`. The repo's own `.gitignore` is project-owned and the sync never touches it, so the folder ignores itself. Every write is atomic: the content goes to a temporary file in the same folder, then is renamed over the old one, so a reader never sees half a file. Paths inside both files are relative to the repo root, so a file downloaded from CI still reads correctly.

## The run file, format version 1

```json
{
  "format": "project-os/test-run",
  "version": 1,
  "id": "20261022T101500Z-48213",
  "repo": "your-trainer",
  "source": "pre-push",
  "commit": "8bf1562c0d…",
  "branch": "main",
  "host": "edwins-mac",
  "pid": 48213,
  "started": "2026-10-22T10:15:00Z",
  "updated": "2026-10-22T11:25:03Z",
  "finished": null,
  "state": "running",
  "commands": [
    {
      "index": 1,
      "tests": ["TST-0022", "TST-0023"],
      "command": "./gradlew :app:connectedAndroidTest",
      "state": "failing",
      "started": "2026-10-22T10:15:01Z",
      "seconds": 212.4,
      "exit": 1,
      "reason": "iOS app killed before the test runner connected",
      "log": ".project-os/runs/20261022T101500Z-48213/logs/001.log",
      "progress": {"done": 60, "total": 60, "failed": 1}
    }
  ]
}
```

- `source` is `pre-push`, `local` or `ci`. `run-tests.py --source` sets it, and `--pre-push` sets `pre-push`; without either it is `ci` when the `CI` variable is set, else `local`.
- The run's `state` is `running` until it ends, then `passing` or `failing` (the runner's exit code: 0 or 1), or `interrupted` when the runner was stopped by a signal. A reader that finds `running` on the same `host` with a `pid` that is no longer alive shows the run as stopped.
- `commands` lists every command once, in the order it runs. Notes that share a command share one entry, and `tests` names them all. The `--ci` suite run is one entry naming every test note it covers.
- A command's `state` is `waiting`, `running`, `passing`, `failing`, `unrunnable` or `timed_out`, or `interrupted` for the command that was running when the runner was stopped, or `skipped` for a command the pre-push run did not run. A timed-out command still counts as unrunnable for the runner's exit code and printed summary, as before. A command that exits 75 is `unrunnable`: it said its environment was not usable (`TESTING.md`, "Automated tests").
- `skipped` comes only from `run-tests.py --pre-push` (project-os-dev FEAT-0043). Its `reason` says why: "needs network" for a note whose `needs:` the run skips, or "the pre-push budget of 15 min ran out". A skipped command never makes the run fail, and is not finished in the sense of having a verdict; CI runs it.
- `flaky: true` is present on a command that failed in CI and passed when the runner ran it a second time (project-os-dev TASK-0227). Its `state` is `passing` and its `reason` holds the first run's last line. Only a run in CI runs a failing command again; `PROJECT_OS_CI_RETRIES=0` turns that off.
- `label` is present on an entry that names no test notes, such as a declared pre-push suite ("suite 1"). A reader shows it where it would show the first test ID.
- `started` and `seconds` are empty until the command starts and ends. `exit` is its exit code, or empty when it timed out or could not start.
- `reason` is one short line: the last line of output, "timed out after 600 s", "command not found", "the environment was not usable (exit 75)", or a skipped command's reason.
- `progress` is the newest line the command reported (below), or empty.
- The runner rewrites the file when each command starts and ends, and when a command's progress line changes, at most about once a second.

A reader must ignore keys it does not know. A change that would break a reader raises `version`; a reader shows a version it does not know as unreadable rather than guessing.

## Progress lines from a command

The runner sets `PROJECT_OS_TEST_PROGRESS` to a file path for each command. A command may append lines to it, one JSON object per line:

```
{"done": 12, "total": 60, "now": "AddRiderFlowTest"}
{"done": 13, "total": 60, "failed": 1, "now": "EditRiderFlowTest"}
```

Every key is optional: `done` and `total` are counts of whatever the command runs (test classes, test cases, steps), `failed` is how many have failed so far, and `now` names what runs now, in a few words. The runner copies the newest line that parses into the command's `progress`. A command that ignores the variable still runs and shows as one block. The test-authoring skill shows how a Gradle build or an `xcodebuild` run reports these lines (`../skills/test-authoring/SKILL.md`, "Reporting progress from a long command").

## The CI file, format version 1

```json
{
  "format": "project-os/ci-status",
  "version": 1,
  "repo": "your-trainer",
  "branch": "main",
  "fetched": "2026-10-22T11:30:00Z",
  "error": "",
  "workflows": [
    {
      "name": "android-tests",
      "latest": {
        "id": 18734412, "url": "https://github.com/…/actions/runs/18734412",
        "commit": "8bf1562c0d…", "event": "push",
        "status": "completed", "conclusion": "failure",
        "created": "2026-10-22T10:40:00Z", "updated": "2026-10-22T11:02:00Z",
        "failing_tests": ["TST-0022"], "failing_jobs": ["android"], "details": "artifact"
      },
      "last_finished": { "…": "the newest completed run, the same shape; equal to latest when latest has finished" }
    }
  ]
}
```

- `ci-status.py` writes it from `gh run list` on the current branch: for each workflow, the newest run and the newest completed one.
- `ci-status.py --wait` also writes it each time a run on the pushed commit changes state, while any is still running, so a reader shows CI running during the wait and not only after it.
- A workflow is **red** when `last_finished.conclusion` is `failure`, `timed_out` or `startup_failure`, and stays red until a later run of it succeeds. It is **running** when `latest.status` is not `completed`.
- `failing_tests` comes from the run's `project-os-test-run-*` artifacts, the run file above uploaded by the workflow (`details: "artifact"`). Without the artifact, `failing_jobs` names the failed jobs from `gh run view` (`details: "jobs"`). Both stay empty for a run that passed.
- `error` is empty, or one sentence saying why the fetch did not happen: no `gh`, not logged in, no network, or an `origin` that is not on GitHub. The previous `workflows` are kept beside it.

## Uploading the run file from a workflow

The template's `validate-docs.yml` uploads `.project-os/runs/` in its `tests` job, after the test step, whether it passed or not. A project's own workflow that runs `run-tests.py`, such as an `android-tests.yml`, adds the same step after its test step:

```yaml
      - name: Upload the test run's progress file, so ci-status.py can name the failing tests
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: project-os-test-run-${{ github.job }}
          path: .project-os/runs/
          include-hidden-files: true
          if-no-files-found: ignore
          retention-days: 14
```

`include-hidden-files` is needed because the folder's name starts with a dot. The job's name in the artifact's name keeps two jobs of one run from colliding; a matrix job adds `-${{ strategy.job-index }}`. `ci-status.py` downloads every artifact whose name starts with `project-os-test-run` and reads each one's `latest.json`. A workflow that runs its tests without `run-tests.py`, such as a plain `./gradlew test`, writes no run file; `ci-status.py` then names its failed jobs instead of its tests.

## Long commands

A sub-agent's prompt cache expires after five minutes without a request, and an agent sends no requests while its own command runs. So the step after a command longer than five minutes writes the agent's whole conversation into the cache again, at 1.25 times the input price instead of the 0.1 times a warm read costs. A main session on a Claude subscription keeps a one-hour cache, and the same habit costs it almost nothing.

A command that may run longer than four minutes therefore runs in the background, and the agent checks on it at least every four minutes. Examples are a full Gradle build, an `xcodebuild` test run, and a wait for an emulator to connect. Each check is one cheap request that keeps the cache warm. A main session is not held to this: it hands such a run to a helper and ends its turn (`LIFECYCLE.md`, "Execution").

Start the command in the background with its output and exit code in files. In Claude Code, that is the Bash tool's `run_in_background`; elsewhere, `nohup sh -c '…' &`.

```bash
L=${TMPDIR:-/tmp}/gradle-test; rm -f "$L.exit"
./gradlew testDebugUnitTest > "$L.log" 2>&1; echo $? > "$L.exit"
```

Then check in the foreground, and repeat until the exit file appears. Each check returns when the command ends, or after at most 230 seconds:

```bash
L=${TMPDIR:-/tmp}/gradle-test
for i in $(seq 1 46); do [ -e "$L.exit" ] && break; sleep 5; done
tail -n 5 "$L.log"; cat "$L.exit" 2>/dev/null || echo "still running"
```

- **Do not raise a foreground command's timeout to cover the run.** A 30-minute timeout on a foreground build is exactly the wait that lets the cache expire.
- **A wait loop is a long command too.** `until adb devices | grep -q device; do sleep 5; done` gets the same limit of 46 rounds, and is run again until it succeeds.
- **Do not end the turn to wait for the completion notice.** A sub-agent that the notice wakes after more than five minutes starts on a cold cache.
- **A test run started with `run-tests.py` reports its progress at each check:** `python3 tools/scripts/test-status.py`.
