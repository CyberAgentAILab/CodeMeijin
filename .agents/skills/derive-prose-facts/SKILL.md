---
name: derive-prose-facts
description: Keep a document true when the code changes. Use when adding or editing a document that states a value or behavior the code decides (a command-line flag, a key in an output format, a field name, an exit status, a file path, a command or a name), or when asked to stop a document drifting from the code. Each such fact ends up referred to, derived from its owner, or checked against it, and a renamed fact stops the build instead of leaving old text.
---

<!-- Generated from rules/ by `uv run python -m rule_documents`. Edit rules/ and run that command; CI rejects an edit made here. -->

# Derive prose facts: list → own → refer, derive or check → mutate

This skill names nothing in any one project. Answer each question below from
the project you are working in. Read the project's contributor guide first:
it may state how documents are generated or checked. Treat it as a starting
point, and confirm it against the code in Q5.

## The questions

Answer these for the document you are writing or editing.

- **Q1 — Which statements become false when the code changes?** Ask of each
  sentence: "If someone renamed or changed X in the code, configuration or
  data, would this sentence be wrong?" Each such X is a **fact**.
  - One sentence can hold several facts. List each one.
  - A paraphrase of a name, such as "location" for three fields, is a fact
    too. Only the exact name can be checked, so replace the paraphrase with
    the names, or refer to the owner.
  - A fact is a **value** (a name, a number, a path) or a **behavior** (for
    example, "status 1 always comes with a report").
- **Q2 — Which single place decides each fact?** Follow the fact from the
  prose to the code that acts on it at run time: the argument parser, the
  exit call, the serializer, the package or build manifest, the file that
  declares a name. That place is the fact's **owner**.
  - A sentence that covers several programs has one owner per program. When
    the owners disagree, the sentence is wrong. Split it, or state only what
    every owner does.
  - A default the language or platform supplies, such as exit status 0 on
    success, has no owner in the project. Leave it as plain prose.
  - When the owner contradicts the prose, record it now. The fix is its own
    commit (Step 5).
- **Q3 — Does the reader need the value in the prose at all?** Refer instead
  when the reader can get the value from the owner or from the tool's own
  help output without leaving their task. For example, `--help` usually
  lists flags but not exit statuses.
- **Q4 — Can a program read the fact from its owner by name?** A bare
  literal at the owner cannot be found by name. It needs a name there first:
  a constant, a schema field, a configuration key. A behavior has no name to
  read; it needs a behavior test instead (the check rung).
- **Q5 — What in the project already reads or checks these facts?** Search
  in this order, and reuse what you find:
  1. the owner's identifier across the whole repository: an existing reader
     of the fact is the first thing to reuse;
  2. a "generated" notice at the top of documents, and the code that writes
     it;
  3. a tool that rewrites a marked region inside a handwritten document;
  4. a documentation build step, or a CI job that fails when a generated
     file differs.

  Build a new mechanism only when none exists.
- **Q6 — What happens when the fact is renamed or removed?** The answer must
  be "the build stops" or "a check fails". "The old text stays" is wrong. For
  a referred fact, the reference must stop resolving, so the project's link
  or reference check fails.
- **Q7 — What happens when the value changes?** For a derived fact, the next
  generation run updates the document. For a checked fact, a check reports
  it as out of date. For a referred fact, nothing happens: the prose does
  not state the value.

## The ladder: refer, derive, check

Choose one rung for each fact. Start at the top. Go down only when the rung
above does not serve the reader, and record why.

1. **Refer.** Remove the value from the prose and point to its owner, by a
   link or a name the project's link or reference check resolves. A later
   change to the value touches no document.
2. **Derive.** A tool fills the value from its owner. A later change touches
   only the owner. Either the whole document is generated, or a tool
   rewrites a marked region of a handwritten document. Convert a whole
   document to generated when an agent loads it or it states many facts,
   and the project's generator can take it whole. Otherwise use a marked
   region, if the project has a tool for one.
3. **Check.** The document keeps the fact as typed text, and a test fails
   when the two differ. For a value, the test finds the one statement that
   states this fact (its sentence, table cell or marked region), and compares
   the value there with the owner. A match elsewhere in the document is not
   enough: it can belong to another fact. For a behavior, the test runs the
   program and asserts the behavior the document states.

## Steps

1. **List the facts** (Q1).
2. **Find each owner** (Q2), and record every contradiction you find.
3. **Choose a rung** for each fact (Q3 and the ladder).
4. **Name each literal at its owner** (Q4). Make this change its own commit:
   it changes code, not documents.
5. **Fix the wrong text.** Correct each contradiction from Step 2 in its own
   commit, before the change in mechanism, so a reviewer sees the change in
   meaning on its own.
6. **Implement the rung** with what Q5 found. A reader you add must fail
   when its owner no longer holds the fact (Q6). It must never fall back to
   a default text. For a derived fact, the document must then equal the
   corrected text from Step 5, except for any generated notice.
7. **Mutate each owner** and expect the results Q6 and Q7 state for its
   rung:
   - Derived or checked fact: rename the owner, then change its value. Each
     mutation must stop the generator, make the check report the document as
     out of date, or fail a test.
   - Referred fact: rename or move the owner. The reference check must fail.
     A change of value must leave the document valid.

   Undo each mutation without discarding other uncommitted work. A mutation
   with the wrong result means the document does not follow that owner; fix
   it and mutate again.
8. **Report** each fact with its owner, its rung, the reason for a rung
   below "refer", each contradiction found, and the result of each
   mutation.
