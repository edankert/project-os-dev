---
type: "[[plan]]"
title: "Delivery plan: an agent says when it will need you again"
status: active
owner: user:edwin
created: 2026-12-29
updated: 2026-12-29
source: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
implements: ["[[FEAT-0045-An-Agent-Says-When-It-Will-Need-You-Again]]"]
related: ["[[project-os-cockpit#FEAT-0189-The-Cockpit-Shows-When-Each-Project-Will-Need-You-Again]]"]
---

# Delivery plan: an agent says when it will need you again

## Delivery sequence

1. [[TASK-0239-An-Agent-States-And-Saves-When-It-Will-Need-You-Again|TASK-0239]]: the script, `ESTIMATES.md`, the rule and the script's tests. The file format is fixed here.
2. [[TASK-0240-The-Project-Line-Shows-The-Estimate-And-The-End-Of-The-Turn-Closes-It|TASK-0240]]: the mod, the reminder hook and their tests.
3. Sync the template to project-os-dev and project-os-cockpit.
4. The cockpit builds [[project-os-cockpit#FEAT-0189-The-Cockpit-Shows-When-Each-Project-Will-Need-You-Again]] against the format.
5. The owner runs [[TST-0054-An-Agent-Says-When-It-Will-Need-You-Again-And-Keeps-The-Time-Current|TST-0054]] and the cockpit's TST-0125 in one sitting; then the independent review.

## Dependencies

- **Hard:** TASK-0240 calls TASK-0239's script.
- **Soft:** the cockpit can start from the contract in the feature note, before step 3.
