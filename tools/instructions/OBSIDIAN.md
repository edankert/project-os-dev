---
type: instruction
id: INSTR-OBSIDIAN
status: active
owner: group:maintainers
created: 2026-01-26
updated: 2026-09-12
tags: [instructions, obsidian]
---

# Obsidian-enabled conventions (optional)

## Linking
- Prefer Obsidian wiki links using the **filename without `.md`** (e.g. `[[TASK-0001-Foo]]`), not full paths.
- This implies filenames should be unique across the docs set; if a filename is not unique, use a path-qualified link.

## Properties
- Property keys should generally be **single names** (single token; avoid spaces). Prefer simple keys over verbose variants.
- Use **links** in properties instead of bare IDs whenever the target is another note in this docs set.
  - Example: feature `tasks:` should contain links to task notes, not raw `TASK-####` strings.

## Naming
- Filenames should include the stable ID plus a short descriptor:
  - Issues: `ISS-0001-Short-Problem.md`
  - Features: `FEAT-0001-Short-Name.md`
  - Tasks: `TASK-0001-Short-Action.md`
  - Tests: `TST-0001-Short-Description.md`
  - Changes: `CHG-YYYYMMDD-Short-Description.md`
  - Risks/Reqs/ADRs/Workflows: same pattern (`ID-Short-Description.md`)

## Workspace setup (three-pane cockpit)

The docs set ships two Bases views (`docs/__bases__/`) designed for a three-pane layout. Setting it up in a repo, once:

1. Open the repo (or the `docs/` folder) as an Obsidian vault. Enable **Bases** (core plugin) — the `.base` files do nothing without it.
2. **Left pane — navigation:** open `[[NAVIGATION]]` and drag its tab into the left sidebar. It carries per-type views (Features, Phases, Issues, each with an "Open" variant filtered to active statuses). Pin the tab so it survives navigation.
3. **Centre pane — editor:** the note you are reading or editing. Nothing to configure.
4. **Right pane — context:** open `[[CONTEXT]]` and drag its tab into the right sidebar. It filters on `file.hasLink(this.file)`, so it re-renders against whatever note is focused in the centre pane, with tabbed views (All, Tasks, Requirements, Issues, Tests, All (Open)).
5. Save the arrangement (**Workspaces** core plugin → save as e.g. `cockpit`) so the layout can be restored after Obsidian resets panes.

Notes:
- Both files live in `docs/__bases__/`; the `__`-prefixed folder keeps them out of the note trees while staying inside the vault.
- The right pane follows the *focused* note. If it looks empty, the focused note has no inbound links yet — that is information, not a bug.
- Downstream repos get these files from the template sync; per-feature or per-phase `.base` files are deliberately not used (one navigation view plus one context view covers both roles).
- For a browser-based alternative that needs no Obsidian at all, see `tools/cockpit/README.md`.

## Attachments — where a picture lives

- **Put images in `__attachments__/` beside the note that shows them.** The name matches `__templates__` and `__bases__`, and the cockpit's resolver already looks there.
- **Reference a picture with a relative path**: `![Plate 3 — the dial](__attachments__/plate-3.png)`. That form renders in Obsidian, in the cockpit and on GitHub.
- **Obsidian's own `![[plate-3.png]]` also resolves**, by filename across the whole vault. It is what a person gets by pasting an image into a note, so it stays supported — but it means two files with the same name in different folders are one coin toss, which is why a relative path is the convention for anything an agent writes.
- **Caption every picture.** The line under an image is what makes a review about the design rather than about what the reader assumed the design was.

## HTML in a note

HTML written plainly in a note body is rendered by Obsidian and by the cockpit. There is no marker and no fenced block: a fenced ```` ```html ```` block shows source, which is what a fence is for. Four rules, each of which will otherwise cost somebody an afternoon:

1. **No blank line inside an HTML block.** A blank line ends the block, in Obsidian and in the cockpit's Markdown renderer alike, and the rest of your markup renders as text.
2. **No Markdown inside HTML elements.** Obsidian does not parse it, deliberately. `<div>**bold**</div>` shows the asterisks.
3. **Scripts never run.** Obsidian sanitises them away; the cockpit's page policy blocks them. Anything script-driven belongs in a separate `.html` file, which is cockpit-only — Obsidian cannot open one without a community plugin.
4. **Pictures are Markdown images, never `<img>` tags.** Obsidian resolves paths only for wikilinks and Markdown image syntax, so a relative `src` inside raw HTML shows a broken image. This rule is why one design in this fleet grew to 4.6 MB: base64 was the only way an image inside raw HTML survived.

There is also no style isolation. A `<style>` block in a note restyles the page around it, in both applications. Scope your class names, or use inline styles on the elements themselves.

## Callouts

Obsidian's callout syntax is part of the record's vocabulary, not a rendering flourish:

```markdown
> [!note] Accept — 2026-08-12 (user:edwin)
> Decided: what was chosen, and why, in plain words.
```

Used by the decision record (`DECISIONS.md`) and available anywhere prose needs to be set apart. **Both readers must render it** — Obsidian does natively, and a tool that renders project-os notes should too, degrading an unrecognised type to a plain blockquote **with its title kept** rather than printing `[!whatever]` at the reader. Obsidian ships dozens of types; an unknown one is a rendering question, never an error.
