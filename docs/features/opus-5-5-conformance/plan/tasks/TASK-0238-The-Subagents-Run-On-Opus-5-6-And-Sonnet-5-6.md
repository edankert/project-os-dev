---
type: "[[task]]"
id: TASK-0238
aliases: ["TASK-0238"]
title: "The subagents run on Opus 5.6 and Sonnet 5.6"
status: done
phase: "[[PHASE-0003]]"
owner: user:edwin
created: 2026-12-22
updated: 2027-01-01
source: ["Chat, 2026-12-22, in supernote-perspective-guides, on the model for Opus work", "Cockpit card e4ab7a14cd65 of supernote-perspective-guides, 2026-12-22, on changing the template and the Sonnet pins"]
parent: "[[FEAT-0039-Opus-5-5-Prompting-Guide-Conformance]]"
effort: S
due: ""
depends: []
blocks: []
related: ["[[TASK-0156]]"]
tests: ["[[TST-0012]]"]
---

# The subagents run on Opus 5.6 and Sonnet 5.6

The five generated subagents move from the 5.5 models to the 5.6 models. `planner`, `independent-reviewer` and `implementer` run on `claude-opus-5-6`; `closer` and `scout` run on `claude-sonnet-5-6`. With Opus as the main session, the `implementer` runs on `claude-sonnet-5-6`. Decided on 2026-12-22.

The change is in the template, `~/Dev/repos/project-os`, as commit `e330551`, and every repo is synced from it.

## Definition of Done
- [x] `PLANNER_MODEL`, `REVIEWER_MODEL` and `IMPLEMENTER_MODEL` in `tools/scripts/generate-adapters.py` are `claude-opus-5-6`; `CLOSER_MODEL`, `SCOUT_MODEL` and `OPUS_MAIN_IMPLEMENTER_MODEL` are `claude-sonnet-5-6` — evidence: the template's `.claude/agents/` files and `.claude/project-os-routing.json` regenerated with those models; `generate-adapters.py --check` says "all 75 artifacts current"
- [x] `tools/scripts/test-handover.sh` expects the new pins and passes — evidence: "test-handover: 98 assertions, 0 failure(s)" in the template on 2026-12-22. Fourteen assertion lines changed. The lines that use a 5.5 model as the main session's model in a made-up transcript stay as they are
- [x] `tools/adapters/claude-code/ADAPTER.md` states the new pins, the date and whose decision it was, in the pin paragraph and the routing table
- [x] TST-0012's command passes against the changed template — evidence: `bash ../project-os/tools/scripts/test-codex-adapter.sh` on 2026-12-22:  | OK

## Steps
- [x] Change the six constants and their comments.
- [x] Change the assertions in `test-handover.sh` that name a pin.
- [x] Regenerate the template's `.claude/agents/` and routing table, run `--check` and both test scripts.

## Notes
- **Not measured.** The pins came from two cost measurements on the 5.5 models: project-os-cockpit's `docs/reference/model-routing-benchmark-2026-11-20.md` and `docs/reference/model-routing-opus-in-front-2026-11-21.md`. Neither was run again on the 5.6 models. `ADAPTER.md` already says the pins are a choice revisited at each model release.
- **A new session is needed.** A session that was already running keeps the agent definitions it started with ([[TASK-0156]] found this). The new pins take effect from the next session in each repo.
- **Parent.** [[FEAT-0039-Opus-5-5-Prompting-Guide-Conformance]] is done and its title names Opus 5.5. It is the parent because its goal says "The template's subagents run on the current model", and [[TASK-0156]], the last change of these pins, sits there.
- **Risk scan.** One trigger applies, a new version constraint: an account that cannot run `claude-opus-5-6` or `claude-sonnet-5-6` fails every hand-over to a subagent. Claude Code's model list on 2026-12-22 holds both ids, and its `opus` alias already resolves to `claude-opus-5-6`. No `RISK-*` was opened.
- **Sonnet main session.** The routing table still has no row for a Sonnet or Haiku main session. Nothing changed there.

## Handoff (2026-12-22)
- **Done:** the change is in project-os `e330551`, pushed, with a green `validate-docs` run (51020878793). The change note is [[CHG-20261222-The-Subagents-Run-On-Opus-5-6-And-Sonnet-5-6]]. This repo and the 25 other repos that sync from the template were synced from `e330551`; in each the generator's agent files name the 5.6 models.
- **Next:** nothing in this task. On 2026-12-22 the syncs and this repo's notes for the task were left uncommitted, because the go-ahead covered only the template commit, the change note and the syncs. The notes were committed on 2027-01-01.
- **Set aside:** measuring cost on the 5.6 models, because the decision covered the pins and not a benchmark.
- **Decided on 2026-12-22:** Opus work moves to Opus 5.6, in the template and not only in one repo, and the Sonnet pins move to 5.6 with it. Three steps were approved: commit and push the template change and wait for green CI; write the change note with the commit's hash; sync project-os-dev and the other repos.
