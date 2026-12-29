# project-os-dev

This repo tracks the development of the [project-os](../project-os) template using project-os's own documentation system.

The session-start hook prints the current focus and in-flight work from SNAPSHOT.yaml; open the whole file only to look something up.
Read CONTEXT.md for the full project-os contract, edit policy, and invariants.

## project-os documentation system (core rules -- always active)

@tools/instructions/LIFECYCLE.md

## Reference instructions (read when relevant)

These files contain detailed rules. Read them when performing the related operation:
- Status values and transitions: tools/instructions/STATUSES.md
- Quality gates and close-out checks: tools/instructions/QUALITY.md
- Snapshot structure and update rules: tools/instructions/SNAPSHOT.md
- Allowed taxonomy values: tools/instructions/TAXONOMY.md
- Required link graphs: tools/instructions/TRACEABILITY.md
- ADR conventions: tools/instructions/DECISIONS.md
- Ownership rules: tools/instructions/OWNERSHIP.md
- Obsidian conventions: tools/instructions/OBSIDIAN.md
- Writing clearly (prose, commit messages, replies): tools/instructions/WRITING.md
- Handoff/recovery: tools/instructions/HANDOFF.md
- Importing from existing projects: tools/instructions/IMPORTING.md
- Syncing template updates: tools/instructions/SYNCING.md
- Hook contracts: tools/instructions/HOOKS.md
- Markdown formatting: tools/instructions/MARKDOWN.md
- Acceptance tests and the release walk: tools/instructions/TESTING.md
- Test runs and CI results you can watch: tools/instructions/TEST-RUNS.md
- When the person is needed again (estimates): tools/instructions/ESTIMATES.md

## Skill playbooks (read before performing these operations)

- Issue intake: tools/skills/issue-intake/SKILL.md
- Phase planning: tools/skills/phase-planning/SKILL.md
- Feature scaffold: tools/skills/feature-scaffold/SKILL.md
- Task breakdown: tools/skills/task-breakdown/SKILL.md
- Close-out: tools/skills/close-out/SKILL.md
- Change note: tools/skills/change-note/SKILL.md
- Status transition: tools/skills/status-transition/SKILL.md
- Snapshot sync: tools/skills/snapshot-sync/SKILL.md
- Test authoring: tools/skills/test-authoring/SKILL.md
- ADR authoring: tools/skills/adr-authoring/SKILL.md
- Risk scan: tools/skills/risk-scan/SKILL.md
- Independent review: tools/skills/independent-review/SKILL.md
- Docs audit: tools/skills/docs-audit/SKILL.md
- Ad-hoc intake: tools/skills/ad-hoc-intake/SKILL.md
- Inbox triage: tools/skills/inbox-triage/SKILL.md
- Workflow authoring: tools/skills/workflow-authoring/SKILL.md
- Backlog grooming: tools/skills/backlog-grooming/SKILL.md
- Risk mitigation: tools/skills/risk-mitigation-planning/SKILL.md
- Impact analysis: tools/skills/impact-analysis/SKILL.md
- Adapter sync: tools/skills/adapter-sync/SKILL.md
- Release preparation: tools/skills/release-prep/SKILL.md
- Release verification: tools/skills/release-verification/SKILL.md
- Project init: tools/skills/project-init/SKILL.md
- Project derive: tools/skills/project-derive/SKILL.md
- Design authoring: tools/skills/design-authoring/SKILL.md
- Release test procedure: tools/skills/release-test-procedure/SKILL.md
- Release test preparation: tools/skills/release-test-prep/SKILL.md
## Key Files
- `SNAPSHOT.yaml` — canonical project state
- `CONTEXT.md` — LLM operating contract
- `docs/INDEX.md` — documentation index

## What This Repo Tracks
- Features, requirements, ADRs, and tasks for evolving the project-os template
- The template itself lives in `~/Dev/repos/project-os` — changes planned here are implemented there
- This repo is the planning/tracking layer; the template repo is the implementation target
