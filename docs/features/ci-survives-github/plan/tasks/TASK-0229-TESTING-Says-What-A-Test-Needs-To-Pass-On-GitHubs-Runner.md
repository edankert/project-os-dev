---
type: "[[task]]"
id: TASK-0229
aliases: ["TASK-0229"]
title: "TESTING.md says what a test must do to pass on GitHub's runner"
status: doing
phase: ""
owner: user:edwin
created: 2026-12-19
updated: 2026-12-19
source: ["[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"]
parent: "[[FEAT-0044-CI-Goes-Red-Only-For-A-Real-Failure]]"
effort: "XS"
due: ""
depends: []
blocks: []
related: []
tests: ["[[TST-0053-A-Push-Gets-A-Docs-Verdict-And-A-Tests-Verdict-And-A-Flaky-Test-Is-Named]]"]
---

# TESTING.md says what a test must do to pass on GitHub's runner

Several red CI runs came from tests that only pass on the author's Mac: a fixed wait, an exact floating-point fingerprint, a path to a sibling checkout or a local virtualenv. TESTING.md says nothing about this today, so the next test written will repeat them.

## Definition of Done
- [x] TESTING.md, "Automated tests — executed by CI", gains three rules, each with one real failure as its example:
  - A test waits for the event it needs, not a fixed time. Example: supernote-perspective-guides TST-0004 and TST-0005, which failed in turn until their fixed 760 ms waits were replaced.
  - A test does not compare exact floating-point output across machines; it compares within a tolerance or compares something stable. Example: supernote-tone-fill 5bea8ef, "139:292b8016" against "139:6fd30665" on Linux.
  - A test reads nothing outside the commit (no sibling checkout, no built artefact, no local virtualenv) unless the workflow provides it. Examples: project-os-cockpit reading `/home/runner/Dev/repos/project-os`; your-sudoku TST-0072 running `./.venv/bin/python`; `gradlew` committed without its executable bit.
- [x] `tools/skills/test-authoring/SKILL.md` links to the rules by heading instead of restating them (WRITING.md rule 12).
- [x] `test-writing-rules.sh` or `test-word-budgets.sh` still pass, if they cover TESTING.md.

## Steps
- [x] Write the rules
- [x] Link them from the test-authoring skill

## Notes

- The `gradlew` example is a file mode, not a test, but it fails the same way: it works on the author's machine and not on the runner. The rule can mention `git update-index --chmod=+x gradlew`.

## Result

2026-12-19, in the template's working tree (not committed): the three rules are one bullet with three sub-bullets under "Automated tests — executed by CI" in TESTING.md, and the test-authoring skill points at it. `test-writing-rules.sh`, `test-word-budgets.sh` and `generate-adapters.py --check` pass. The task stays `doing` until TST-0053 is settled.
