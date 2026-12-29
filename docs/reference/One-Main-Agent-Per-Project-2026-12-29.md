---
type: "[[reference]]"
id: REFERENCE-ONE-MAIN-AGENT-20261229
aliases: ["REFERENCE-ONE-MAIN-AGENT-20261229"]
title: "One main agent per project that you can always talk to: what exists today, what is missing, and how to add it"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
scope: "project"
source:
  - "Edwin, 2026-12-29: 'I would like for a project one main agent that is available to talk to always and which delegates the work to other agents, can you also review this and suggest how to add support for this?'"
  - "Claude Code transcripts on Edwin's Mac, 45 days up to 2026-12-29"
  - "https://code.claude.com/docs/en/sub-agents.md, https://code.claude.com/docs/en/hooks.md, https://code.claude.com/docs/en/worktrees.md, read 2026-12-29"
related: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]", "[[ISS-0085]]", "[[ISS-0112]]"]
---

# One main agent per project that you can always talk to

## The answer

**Most of this already exists, so I suggest making it stricter instead of building something new.** Since November the main session is meant to talk to you and hand long work to helpers (cockpit FEAT-0186). Claude Code now runs those helpers in the background, so the main session can answer you while they work. What is missing is anything that makes the main session stay free.

**Step 1 is decided.** On 2026-12-29 Edwin chose to build it for all projects at the next sync, without a trial week in one project first. It is [[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work|FEAT-0046]]. Nothing is copied to a project until he has seen the return times of FEAT-0045 in the cockpit. Steps 2 and 3 are still a proposal.

## What happens today

| Measured over 45 days, all projects | |
|---|---|
| Prompts | 1,660 |
| Prompts that kept the main session busy for over 10 minutes | 336 |
| Of those, prompts that started no helper at all | 125 (37%) |
| Share of the main session's busy time spent in those 336 prompts | 86% |

The busy time includes waiting for you, for example on a permission prompt. Runs over six hours are left out.

## What already works

- **Helpers run in the background.** The main session can end its turn, talk to you, and pick up a helper's result when it arrives.
- **Your permission is asked in the main session.** The prompt names the helper that needs it.
- **The roles exist.** The planner, implementer, closer, scout and reviewer are in every synced project.
- **The cockpit shows each helper** as its own worker card.

## What is missing

1. **Nothing stops the main session from doing the work itself.** There is only a rule and a reminder, and 125 long prompts still started no helper.
2. **Two helpers that write files can collide.** They share one folder. ISS-0085 records one reviewer's test edit showing up in another's run. Claude Code can give a helper its own copy of the repository (a git worktree), but its documentation describes no automatic way to bring the work back, and ISS-0112 shows a push from such a copy damaging the real repository.
3. **A helper cannot ask you a question.** Claude Code removes the question tool from helpers. The helper has to stop and report, and the main session has to ask you.
4. **The project has one focus item.** The document-first check and the project line both assume one piece of work at a time.
5. **A finished helper can stay on its worker card for days** (cockpit ISS-0333). With more helpers this gets more visible.
6. **The close-out check objects when the main session ends its turn while helpers work.** It sees an unfinished task and tells the session to carry on. This happened on 2026-12-29 while two helpers were building TASK-0239 and TASK-0847. Claude Code tells the check which helpers are still running, so it can let that stop through.

## What I suggest

**Step 1: the main session stays free** (decided, [[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work|FEAT-0046]]). Four small changes in the project-os template:

- A rule: the main session answers, plans, hands over and checks. Work longer than about two minutes goes to a helper in the background, and the main session ends its turn.
- A check that acts on it: when the main session itself starts editing code, it is told to hand the work over. It warns at first and can refuse later. Small edits and notes stay allowed.
- The close-out check lets the main session end its turn while a helper is still running, and does its check when the last one is done.
- One helper at a time may write files in a project. Any number may read. A second writing job waits in line, and the main session tells you so.

**Step 2: each job has its own line.** Each helper gets its own return time, so the cockpit shows when each job is due. The main card says it is free to talk. ISS-0333 is fixed first.

**Step 3: several writers at once.** Each gets its own copy of the repository, and the closer brings the work back. This needs ISS-0112 fixed and is only worth it if jobs really queue up.

## Why not a special main-agent definition

Claude Code can run the main session as a custom agent with its own list of allowed tools. That would enforce the split completely. But the custom prompt replaces Claude Code's own instructions, and I have not tested how the tool list behaves in Code Mode, which every cockpit terminal uses. The check in step 1 gives most of the effect and is easy to switch off. The custom agent is the fallback if the check is ignored.

## What it costs

In the benchmark of 2026-11-21, a session told to hand over its programming cost between 0.52 and 0.61 of one that did everything itself (cockpit, model-routing-opus-in-front). That was one task, run once per set-up, on the 5.5 models. The risk is quality: in two of those three runs the main session's own note left something out, and the helper built what the note said. A main session that only delegates depends even more on good notes and on checking what comes back.

## How to tell if it works

Measure again one week after step 1 reaches the projects. The script and the baseline are in [[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work|FEAT-0046]], "Measuring". It works if the main session is rarely busy for more than two minutes at a time, and if long prompts without a helper fall well below 37%.
