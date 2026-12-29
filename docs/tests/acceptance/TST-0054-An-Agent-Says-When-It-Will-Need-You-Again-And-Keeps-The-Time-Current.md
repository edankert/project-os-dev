---
type: "[[test]]"
id: TST-0054
aliases: ["TST-0054"]
title: "An agent says when it will need you again, corrects the time, and the line above the prompt shows it"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
scope: feature
level: acceptance
entrypoint: "A project-os repo after the template sync that carries FEAT-0045, in a plain terminal outside the cockpit"
command: ""
last_verified: ""
covers: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
issues: []
tasks: ["[[TASK-0239-An-Agent-States-And-Saves-When-It-Will-Need-You-Again]]", "[[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[project-os-cockpit#TST-0125-Both-Cards-Show-When-You-Are-Needed-Again]]"]
area: "The project line"
after: []
---

# An agent says when it will need you again

## Setup

A synced project-os repo, and Claude Code started in a plain terminal, not a cockpit one: the cockpit's terminals hide the project line. Have a job ready that takes about ten minutes and has two parts, and that leaves nothing running in the background.

## Steps

1. Give the agent the job.
2. Read the agent's first message and the line above the prompt.
3. Wait until the first part is finished.
4. Wait until the turn ends.

## Expect

- Step 2: the message says when you are needed again as a clock time with a range, and what might need you sooner. The line shows the same time, such as "back ~14:40".
- Step 3: the agent has corrected the time, or says it still holds. It does so also when a background helper did that part (TASK-0245).
- Step 4: the line no longer shows a time.

## Not this check

- The two cards in the cockpit: project-os-cockpit TST-0125.
- How good the estimate is. The first version is allowed to be rough.
