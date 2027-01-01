---
type: instruction
id: INSTR-WRITING
status: active
owner: group:maintainers
created: 2026-08-31
updated: 2027-01-01
tags: [instructions, writing, clarity, prose]
---

# Writing rules (prose a reader can follow)

`MARKDOWN.md` covers how prose is **formatted**. This file covers whether it can be **understood**.

Scope: everything written for a human — chat replies, commit messages, and the prose inside notes (issues, features, tasks, changes, decisions).

## The failure mode is compression, not length

An agent that knows a codebase well packs a paragraph of meaning into a four-word phrase, invents a private vocabulary for the project, and puts the conclusion three paragraphs down. Every sentence is accurate, and every one costs the reader a decoding step.

Steven Pinker calls this the *curse of knowledge*: once you have chunked an idea into a label, you forget that the reader has not. Reported here on 2026-08-31 by more than one reader: so much terminology, at so abstract a level, that the text was very hard to follow.

## Rules

1. **Point first.** The first sentence says what changed and who notices it. Background comes after. This is the military "bottom line up front" convention, and it applies to a commit subject, a note heading, and the opening line of a reply.
2. **One idea per sentence.** Split at every em-dash and at every "which". A sentence over about 25 words is two sentences.
3. **Concrete subject, real verb.** Something a reader can point at does something. Not "the platform scoping stops at the derived view" but "the release page still lists platforms nobody tested on". Watch for abstract nouns built out of verbs — *scoping, migration, filtering, declaration, enforcement*. They eat the verb and hide who is acting.
4. **Gloss every invented term on first use**, in six words or fewer. "Mutation testing (break the code on purpose, check that a test fails)". If a compound word was coined for this project, it needs a gloss or a plain replacement.
5. **Name what the reader sees before the code symbol.** "The checks page reloaded twice" and then `repaintChecksPage`, never the reverse. A function name is evidence, not narration.
6. **No slogans as headings.** A heading like "Discriminating, not merely red" only parses for someone who already knows the point. State the fact, then the rule.
7. **Say what you mean.** Mannered prose substitutes metaphor and flourish for direct statement: "a dial worth turning" for "a parameter worth varying", "a badge that never empties" for "a status nobody clears", and until 2026-09-03 rule 2 above said "two sentences wearing one hat". When a literal phrase is available, use it. The instruction files are what a model reads before it writes, so a figure of speech there is taught, not merely tolerated.
8. **The final message re-grounds a reader who did not watch the work.** After a long run it is the reader's first look. Drop the working shorthand: no arrow chains, no hyphen-stacked compounds, no labels you invented while working. Name things by what they are, and say who wrote a message and what it said instead of pointing at it by number.
9. **Short by selection, not compression.** Keep a message short by leaving out the details that do not change what the reader does next, not by packing the ones that do into fewer words.
10. **Cadence.** Before starting, say in one line what you are about to do. Close with a recap that stands on its own: what was found, what was done, what is next. A reader who sees only the last message should have the whole picture.
11. **A note says what is true now.** When a task, feature or requirement changes, rewrite it to its current state rather than adding a dated section below the old text. The story of how it got there goes in the change note and the commit message. A standing record, such as an ADR, keeps at most a short dated decision log. Reason: every later reader reads the whole note to find the current state. In this repo TASK-0125 carried four dated sections of history, and your-trainer's FEAT-0122 about forty paragraphs of dated evidence (project-os-dev ISS-0098).
12. **Link a rule by name; do not restate it.** A note that depends on a project rule names the file and heading, such as `TESTING.md`, "The release test", rule 9. Reason: when the rule changes, a copy is wrong, and a search returns the copies alongside the rule (project-os-dev ISS-0092).

## No words of a person

A note states what was decided, reported or required, in plain words of its own, with the date and, where it matters, the version and the device. It holds no direct quote of a person who works on the project, and does not say that a person said, asked, wanted or chose something. Reason: a private repository may be published later.

Not `Sam, 21:54: "this is still not right, the line jumps"` but `Reported 2026-12-29 on 0.0.54: the line jumps when it is released. Tried on a Manta.`

- **Where it applies:** notes, `SNAPSHOT.yaml`, `CLAUDE.md`, comments in code, commit messages, release pages and every other text that can become public.
- **What stays as it is:** screen texts, log lines, error messages, file names and quotations from outside documentation. A person's full name stays where a licence, a README or an author field needs it. Dates, clock times and project names may stay.
- **No real contact data** in notes, test data or pictures: no real postal address, phone number, e-mail address, server address or login. Use `example.com`, `192.0.2.1` and invented people.
- **Checked:** `validate-docs.py` reports `OWNER-WORDS`, an error in a note created or updated since the rule reached the repository.

## Two kinds of message

A line written between tool calls is for someone watching the work: one sentence, present tense, what is happening now, no recap. The final message is for someone who did not watch. Rules 8 to 10 apply to it in full; the one-line opener in rule 10 is the only thing the two share.

## Worked examples

| Instead of | Write |
| --- | --- |
| Two tester-facing fixes, guarded behaviourally rather than by grep | Two bugs Edwin hit while testing a release by hand. The new tests run the real code instead of searching the source for a function name. |
| The picker was doing two jobs: filtering the navigator AND declaring the platform a verdict was earned on, returning '' on All. | One dropdown controlled two things at once: which checks the list shows, and which platform gets recorded when you mark a check. Picking "All" recorded a blank platform. |
| Every renderer guard in that change set is a source-text grep, so it pins the spelling of a call site rather than the behaviour. | Those tests search the source code for a function name. They check that the name is still spelled the same way, not that the screen still works. |
| Discriminating, not merely red. | The test fails for the right reason, not just any reason. |

## Self-check before sending

- Read only the first sentence. Does it stand alone?
- Would someone who joined this project today get through the paragraph without asking what a word means?
- Is every subject something that exists — a person, a screen, a file — rather than an abstraction?

## What this does not mean

It does not mean dropping precision, avoiding technical terms, or writing for a beginner. Technical terms are fine; undefined ones are not. Detail is fine; detail with the conclusion buried under it is not.

Plain prose is usually **longer** than the compressed version. That is the correct trade: brevity bought with the reader's comprehension is not a saving.
