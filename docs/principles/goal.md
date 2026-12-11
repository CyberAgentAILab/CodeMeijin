# Goal

Every principle in this directory serves one goal. This page states that goal,
the hypothesis the principles rest on, and what lies outside the goal. A
proposed principle that serves none of it does not belong here.

## The goal: maintainable code

The goal is **maintainability** as
[ISO/IEC 25010](https://www.iso.org/standard/78176.html) defines it: the degree
to which code can be changed effectively and efficiently. It covers the code,
its tests and its specifications.

The standard divides maintainability into five sub-characteristics. Each one
names a question a maintainer asks before changing the code.

| Sub-characteristic | The maintainer's question |
|--------------------|---------------------------|
| **Analysability** | Can I tell what this code does, and where a change must go? |
| **Modifiability** | Can I change it without breaking what I did not touch? |
| **Testability** | Can I confirm that the changed code is still correct? |
| **Modularity** | Does a change to one part stay inside that part? |
| **Reusability** | Can I use one part without taking the rest? |

## Who maintains the code

An AI coding agent makes most changes, and a human reviews and approves them.
Code is maintainable when **an AI agent can change it cheaply and safely, and a
human can understand and approve that change**.

Both halves are required:

- Code that only an agent can follow is not maintainable. The human who
  approves a change cannot judge it, so every change is accepted unread.
- Code that only a human can follow is not maintainable either. The agent that
  makes the change pays for it in mistakes and retries.

The human is the stricter reader, so the principles are written for human
working memory. An agent that reads code a human can follow loses nothing.

## The hypothesis: keep two quantities low

The principles in this directory do not state the goal directly. Each one is a
technique for keeping two quantities low:

- **Cognitive load**: what a reader must hold in mind to know that one line
  runs. [Cognitive Load](./cognitive_load.md) defines it as a number.
- **Coupling**: the dependency edges between units of code, and their
  direction. A change to one unit reaches every unit that depends on it.

That low cognitive load and low coupling make code maintainable is a
**hypothesis**, tested against the goal: whether code that follows the
principles is cheaper and safer to change.

## Outside the goal

- **Other qualities.** Performance, the speed of writing a first draft, and
  every other quality outside maintainability are not goals of these
  principles. A project that must trade maintainability for one of them
  makes that trade itself; no principle here weighs it.
- **Version-control history.** Commit messages, branches and releases record
  how code changed. They are outside the code, its tests and its
  specifications, so no principle here governs them.
- **A specific agent.** The principles name no AI agent and depend on none.
