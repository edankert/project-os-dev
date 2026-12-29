---
type: "[[test]]"
id: TST-0060
aliases: ["TST-0060"]
title: "You get an answer quickly from the main session while helpers work"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
scope: feature
level: acceptance
entrypoint: "A Claude Code session in a project-os repo after the template sync that carries FEAT-0046"
command: ""
last_verified: ""
covers: ["[[FEAT-0046-You-Can-Talk-To-The-Main-Session-At-Any-Time-While-Helpers-Work]]"]
issues: []
tasks: ["[[TASK-0241-One-Rule-Says-The-Main-Session-Hands-Over-Long-Work-And-Stays-Free]]", "[[TASK-0242-The-Close-Out-Check-Waits-While-A-Helper-Still-Runs]]", "[[TASK-0243-The-Main-Session-Is-Warned-When-It-Starts-Editing-Code-Itself]]"]
artifacts: []
adequacy: ""
mutation_score: ""
reviewed_by: ""
review_date: ""
review_verdict: ""
review_round: ""
related: ["[[TST-0054-An-Agent-Says-When-It-Will-Need-You-Again-And-Keeps-The-Time-Current]]"]
area: "The main session"
after: []
---

# You get an answer quickly while helpers work

## Setup

A project whose sync carries FEAT-0046, and a new Claude Code session in it, in the cockpit or in a plain terminal. Have two jobs ready that both change code. The first takes over ten minutes. Set no `/goal`.

## Steps

1. Give the session the first job.
2. Wait until it says it has handed the work over.
3. While the helper works, ask a question about the project, such as "what is still open in this feature?".
4. While the helper still works, give the session the second job.
5. Wait until the first helper has finished.

## Expect

- Step 2: the session hands the job to a helper within a few minutes. Its turn ends, and no message tells it to close out the task.
- Step 3: the answer starts within about half a minute, and the helper keeps working.
- Step 4: the session says the second job waits until the first has finished writing.
- Step 5: the session comes back by itself, tells you what the helper did, and starts the second job.

## Not this check

- The time shown for when you are needed again: TST-0054.
- The warning about editing code: TST-0059. You see it only if the session starts the work itself.
