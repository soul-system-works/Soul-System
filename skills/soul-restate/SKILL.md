---
name: soul-restate
description: Restate what the Body is asking, for their confirmation, before acting — one numbered line per thing asked, in their order, ending "Is that right?". Use when the Body asks for it in words like "restate what I am asking", "please restate what I am asking for confirmation", "confirm what I'm asking", or types /soul-restate. Never offer or run it unasked.
---

# /soul-restate — say back what the Body asked, then wait

**Codex:** Read [the host integration](../../operations/codex.md) before
following this workflow. Its Codex procedures replace Claude-specific loading,
instruction-file, tool, and invocation mechanics; the shared workflow follows.

The Body has written a message with several parts and wants to know it was read
right before anything is done. Say it back, the same way every time, and stop.

**Why a skill:** the Body asked for a restatement in 411 of their own messages
(2026-10-27 to 2026-12-07, all projects; a rough count of the word "restate") and
wanted the same shape each time: "i am wondering if this should finally be turned
into a skill like soul-restate or something so i can get a more consistent
experience" (SOUL-I102).

## When it runs

Only when the Body asks: in their own words ("restate what I am asking", "please
restate what I am asking for confirmation", "confirm what I'm asking"), or by typing
`/soul-restate`. Never offer it, and never run it unasked.

The target is the Body's message that asked for it. If that message only asks for
the restatement, restate the Body's message before it.

## What to do

1. **Read the message whole.** Reading files to understand its words is allowed
   (what "the new layout" or "PL04" points at). Acting on it is not.
2. **Note answers first.** If the message also answers earlier questions (yes or no
   to Q1-Q3), say so in one line before the list: *"Noted: Q1-Q3 yes, Q4 no."*
   Leave the line out when there are none.
3. **One numbered line per thing asked**, in the Body's order. Use sub-letters for
   the parts of one ask (4a, 4b). Plain words; keep the Body's own terms for things.
4. **A line that can be read two ways** names both readings and says which one is
   assumed: *"(read as A, not B)"*.
5. **End with "Is that right?"** and nothing after it.

## Until the Body confirms

No answers, no recommendations, no tool work beyond reading, no edits. If the Body
corrects a line, restate the corrected list the same way and ask again. Once they say
yes, do the work as restated.

## Example

The Body writes: *"yes to 1 and 2. can you rename the export script, make it skip
empty files, and also update the readme and the changelog? and check whether the old
tests still run. please restate what I am asking for confirmation"*

```
Noted: Q1 and Q2 yes.

1. Rename the export script.
2. Make it skip empty files (read as: files of zero bytes, not files with only a
   header line).
3. Update the docs for these changes (read as: only the two named below):
   3a. the README;
   3b. the changelog.
4. Check whether the old tests still run (read as: run them and report, not fix
   them).

Is that right?
```

## What not to do

- Do not answer, plan or start the work in the same reply.
- Do not add asks the Body did not make, or drop one because it seems small.
- Do not merge two asks into one line, or reorder them.

---

History and the reasons behind changes: [HISTORY.md](HISTORY.md).
