---
type: "[[task]]"
id: TASK-0224
aliases: ["TASK-0224"]
title: "A command longer than four minutes runs in the background and is checked at least every four minutes, so a sub-agent's cache stays warm"
status: done
phase: ""
owner: user:edwin
created: 2026-10-28
updated: 2026-10-28
source:
  - "Edwin 2026-10-28, in project-os-cockpit: \"What happens when one of the sub-agents goes cold ... do we need to / can we do something to avoid the monetary cache hit?\""
  - "Edwin 2026-10-28: \"Can you show me what the result would be if we kept the cache alive every 4 mins?\""
  - "Edwin 2026-10-28: \"draft the rule and sync down-stream\""
parent: "[[FEAT-0042-Test-Runs-And-CI-Results-Can-Be-Seen]]"
effort: "S"
due: ""
depends: []
blocks: []
related: ["[[REQ-0026]]"]
tests: []
---

# A long command runs in the background and is checked every four minutes

Sub-agents re-wrote their whole conversation into the prompt cache after every long build. Claude Code gives a sub-agent a five-minute cache, against one hour for a main session on a subscription (https://code.claude.com/docs/en/prompt-caching.md, "Which TTL each request gets"). An agent sends no requests while its own command runs. So a foreground command longer than five minutes leaves the next step to write the whole conversation again, at 1.25 times the input price instead of 0.1 times.

## What was measured

All on 2026-10-28, from transcripts under `~/.claude/projects/`. Dollar figures use the cockpit's price table (`session_cache.py`), so they are estimates.

- **your-sudoku:** the general-purpose sub-agent building the navigation redesign went cold 6 times in about two and a half hours. Each time followed a foreground Gradle run of 7 to 8.5 minutes, with timeouts of up to 40 minutes. Each restart re-wrote 200,000 to 330,000 tokens. Another sub-agent went cold 4 times, each after a 6-minute wait for the emulator.
- **Every project, the last 14 days:** 214 sub-agents. 34 of them had 114 waits over five minutes between them.

Three ways priced over the same 214 agents:

| | Estimated cache cost |
|---|---|
| As they ran | $1,718 |
| `subagentPromptCacheTtl: 1h` for every sub-agent | $1,683 |
| A check every four minutes during each wait over five minutes (484 checks) | $1,588 |

The one-hour setting saves little because every sub-agent pays the higher write price (2 times instead of 1.25), and most never wait five minutes. The checks cost nothing when there is no wait. Edwin chose the checks.

## What changes

- `tools/instructions/LIFECYCLE.md` gets the rule, with its reason, as the first line under Execution. It is the file every repo's CLAUDE.md imports. General-purpose and custom sub-agents load CLAUDE.md; Explore and Plan do not, but they do not run builds.
- `tools/instructions/TEST-RUNS.md` gets a "Long commands" section with the recipe: start in the background with the output and exit code in files, then a foreground check that returns within 230 seconds, repeated.
- LIFECYCLE.md stays under REQ-0026's 1,000 words (997) without dropping a rule:
  - the opening line no longer says each rule carries "a reason and a link", which REQ-0026 stopped requiring on 2026-09-03;
  - four headings lose parentheticals that repeat the line below them: Test storage, Execution, Snapshot retention, Risk scan triggers;
  - the inbox line says "undecided external material"; the question line says "A question alone needs no preflight."
- Left as they were, because something quotes them: the Preflight and Close-out headings (HOOKS.md, QUALITY.md, the planner agent) and the pause rule's wording and links (`test-pause-rule.sh`).

## Definition of Done

- [x] LIFECYCLE.md carries the rule and is under 1,000 words; TEST-RUNS.md carries the recipe; the Cursor copy is regenerated. *Evidence:* project-os `b6ac056`; `wc -w` 997; `test-word-budgets.sh` 3 assertions, 0 failures; `generate-adapters.py --check` current.
- [x] The template's CI test loop passes. *Evidence:* every `tools/scripts/test-*.sh` (40), the three Python harnesses, `run-tests.py --ci` and `validate-docs.sh`, with no failure. The first run failed `test-pause-rule.sh`, which anchors the pause rule's wording; that wording was restored.
- [x] Committed in project-os and synced into every repo under `~/Dev/repos/`. *Evidence:* a `Sync project-os template b6ac056` commit in each of the 12 repos, made in a clean worktree at the repo's HEAD and fast-forwarded, except project-os-cockpit, whose tree was clean (its bundled validator follows; Python 2426 passed); `validate-docs.sh --as-committed` passes in each except your-health, whose `.gitignore` excludes `.claude/settings.json` so a fresh clone fails the adapter check before and after the sync.
