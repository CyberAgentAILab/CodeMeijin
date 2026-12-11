# Cognitive Load

Every other principle in this directory keeps one quantity low. Size limits,
argument limits, early returns, flat call chains and descriptive names are all
techniques for the same job.

This document defines that quantity. Once the quantity has a definition, each
technique can be *derived* from it. Without a definition, each technique would
only sit beside the others as a separate claim.

## The definition

> The cost of a line is the number of **facts** you must hold to know that line
> runs. Facts come only from constructs that **enclose** the line, and each
> contributes the **conjuncts** of the condition under which its body is
> entered. A function's depth is the maximum over its lines.

In short: pick one line, and count what must be true for that line to run. Only
the constructs that hold the line inside them add anything. The depth of the
function is the cost of its worst line.

One condition does not always add one fact.
[Fact, test, conjunct](#fact-test-conjunct) states the exact rule.

The definition is a procedure, not a feeling. Give it a function and it returns
a number. Two readers who apply it get the same number. That is the whole
point.

An intuition such as "how much you have to keep in your head" cannot settle an
argument about one specific function. This definition can.

## The vocabulary

The words this document counts with sit on three axes. Each axis answers a
different question:

- **what** you count,
- **how far** you sum it,
- **which** unit a given question asks for.

Readers mix the axes up. They take a word from one axis and read it as a word
from another. That is what makes the counts look like they disagree with each
other. Each table below maps one axis, and the section it links to defines its
words in full.

A **construct** is a statement with a body. An `if`, a `for`, a `while`, a
`try`, a `match`, a `with` and a nested `def` are all constructs.

What charges is one **body**, not one statement. One statement can hold several
bodies, and each body is entered under a different condition. An `if` charges
its body the conjuncts of its test, and its `else` the conjuncts of the
negation.

A body's charge is what must hold for that body to be entered. So a `with`
body, a `try` body and a `finally` body charge nothing. Nothing decides whether
they run.

The last column of every table below measures this function:

```python
def find_first_pair(rows):
    for row in rows:               # charges its body 1
        if row and len(row) == 2:  # charges its body 2
            return row             # this line costs 3
    return None


assert find_first_pair([[], [1, 2]]) == [1, 2]
assert find_first_pair([[1]]) is None
```

### What you count: one unit, three stages

| Word | What it is | How it relates to the row above | In `find_first_pair` |
|------|------------|---------------------------------|----------------------|
| a **proposition** | one complete claim that is either true or false | what a *test* splits into, at `and` and `or` only | `len(row) == 2` is one, because `==` joins values |
| a **conjunct** | a proposition a reader can rely on inside the block a test guards | the connective decides which propositions survive | `and` keeps both, so the `if` body has 2 |
| a **fact** | a conjunct, counted from a line inside that block | a line holds one from every construct that *encloses* it | `return row` holds 3: 1 from the `for`, 2 from the `if` |

The three stages run in order. Split the test into propositions. Keep the
conjuncts. Then count them from a line as facts.

[Fact, test, conjunct](#fact-test-conjunct) defines the split, and
[Enclosure](#enclosure) defines which constructs a given line pays for.

### How far you sum: three levels

| Word | What it measures | Over what | In `find_first_pair` |
|------|------------------|-----------|----------------------|
| a construct **charges** *n* | what one enclosing construct adds to the block it encloses | one construct's body | the `if` charges 2, the `for` charges 1 |
| the **cost** of a line | the facts a reader holds to know that line runs | sum over the constructs enclosing it | `return row` costs 3 |
| the **depth** of a function | the cost of its most expensive line | maximum over its lines | 3, on `return row` |

So the word *cost* on its own always means one line's cost. It is always in
facts, and it is always the total. A single construct has no cost of its own;
it **charges**.

*Charges* and *cost* work in any unit, as long as the unit is named. The step
rules below charge a nested definition one step. *Depth* is different: it is
facts only, because it is defined as a maximum over lines.

### Which unit applies: three questions

| Question | Unit | The whole function | In `find_first_pair` |
|----------|------|--------------------|----------------------|
| **Q-enter** — under what circumstances does this line run? | a fact | its **depth**: the maximum over its lines | 3 |
| **Q-read** — what must I hold to understand this function? | a **step**, one statement the reader walks | its **count**: the sum over its body | 4: the `for`, the `if`, and two `return`s |
| **Q-call** — what must I supply to call this? | a parameter | the length of its signature; no level applies, because nothing encloses a parameter | 1: `rows` |

The definition above answers Q-enter. [Three questions, three
counts](#three-questions-three-counts) develops the other two. It also shows
why one number cannot decide every limit.

A class adds two questions of its own, Q-use and Q-state. [Two questions about
a class](#two-questions-about-a-class) states them.

### The operation: discharge

Write the test as `if is_pair(row):`. The name **discharges** both
propositions. The `if` then charges 1, `return row` costs 2, and the depth is
2.

The count stays 4. The `if` is still one statement, and `is_pair` is a helper
beside `find_first_pair`. It is measured from zero on its own, not counted
inside `find_first_pair`.

[Discharge](#discharge-why-extraction-is-always-the-fix) is the one operation
in this vocabulary, and it works in every unit. A nested definition is one step
for the same reason a call is one proposition.

### Every word in one place

This table is a reminder, not the definition. The section named in the last
column states each word in full.

| Word | Plain meaning | Stated in full in |
|------|---------------|-------------------|
| **construct** | a statement that has a body | [The vocabulary](#the-vocabulary) |
| **body** | the block of lines inside a construct | [The vocabulary](#the-vocabulary) |
| **test** | the expression a construct evaluates to decide whether its body runs | [Fact, test, conjunct](#fact-test-conjunct) |
| **proposition** | one complete claim that is either true or false | [Fact, test, conjunct](#fact-test-conjunct) |
| **conjunct** | a proposition you can rely on inside the block a test guards | [Fact, test, conjunct](#fact-test-conjunct) |
| **fact** | a conjunct, counted from a line inside that block | [Fact, test, conjunct](#fact-test-conjunct) |
| **encloses** | a construct encloses a line when the line sits inside the body that construct decides to enter | [Enclosure](#enclosure) |
| **charges** *n* | what one enclosing construct adds to the block it encloses | [What each construct adds](#what-each-construct-adds) |
| **cost** | the facts a reader holds to know one line runs | [How far you sum](#how-far-you-sum-three-levels) |
| **depth** | the cost of the most expensive line in a function | [How far you sum](#how-far-you-sum-three-levels) |
| **step** | one statement the reader walks | [Three questions, three counts](#three-questions-three-counts) |
| **count** | the steps in a function body, summed | [Three questions, three counts](#three-questions-three-counts) |
| **discharges** | a name stands in for what it summarizes, so the reader holds the name instead | [Discharge](#discharge-why-extraction-is-always-the-fix) |
| **instance member** | a member whose value differs from one object of the class to another | [Two questions about a class](#two-questions-about-a-class) |
| **constant** | a member whose value the source code fixes, so it is the same for every object of the class | [Two questions about a class](#two-questions-about-a-class) |
| **input** | a parameter of a method, or an instance member the method reads | [Two questions about a class](#two-questions-about-a-class) |
| **public name** | a member or a method that the class offers to its user, not marked private by a keyword or a naming convention | [Two questions about a class](#two-questions-about-a-class) |

## Fact, test, conjunct

A **fact** is a proposition that must be true for the line to run. It is not an
expression and not a token. It is a complete claim that is either true or
false.

"`weight` is positive" is a fact. "`weight`" is not a fact, and neither is
"`>`".

A **test** is the expression a construct evaluates to decide whether its body
runs. For an `if` and a `while`, the test is the condition. Other constructs
hold something else in that place: a `for` has an iterable, an `except` has a
type, and a `case` has a pattern.

One test may carry several facts at once. So counting tests is not the same as
counting facts.

A test splits into propositions **only at the connectives `and` and `or`**,
because those alone join propositions. Every other operator joins *values* into
a single proposition: comparison, arithmetic, attribute access, and a call.

A name **discharges** the facts it stands for. The reader holds the name and
not what the name summarizes. This is why a call counts as one proposition,
however much work it does inside.
[Discharge](#discharge-why-extraction-is-always-the-fix) below turns this into
the reason extraction is always the fix.

| Test | Propositions | Why |
|------|--------------|-----|
| `ready` | 1 | the truthiness of one value |
| `len(items) > 3` | 1 | `>` joins values, not propositions |
| `not is_ready(job)` | 1 | a negated proposition is still one proposition |
| `isinstance(node, list)` | 1 | a call yields one truth value |
| `all(check(item) for item in items)` | 1 | the quantifier is inside a call, discharged by its name |
| `a and b and c` | 3 | two connectives, three propositions |
| `0 < value < 10` | 1 | one comparison chain — a [stated approximation](#stated-approximations) |

The **conjuncts** of a condition are the propositions a reader can rely on
*inside* the block it guards.

For `a and b and c`, that is all three. For `a or b`, it is one: "at least one
of them held". `or` short-circuits, so the reader cannot tell which side fired.
Which one fired is not merely irrelevant — from inside the block it is
unknowable.

## Enclosure

A construct **encloses** a line when the line sits inside the body the
construct decides to enter. In short: the line is inside that body.

This one word does a lot of work. Without it, we would have to write two more
rules by hand:

- **Siblings take the maximum, not the sum.** To read the second `if` in a row,
  you do not have to hold the first one's condition. The first `if` does not
  enclose the second.
- **A guard is free.** A line *after* an `if` is not inside that `if`, so it
  holds nothing from it. Guards written one after another stay flat, and no
  exemption has to be written for them.

The second point deserves a plain statement, because it turns a common shortcut
around. We do not prefer guard clauses because some rule pardons them. We
prefer them because they genuinely enclose nothing:

```python
def parse_port(raw):
    if raw is None:      # its body holds 1 fact
        return 0
    if not raw.isdigit():  # also 1 — not 2; the first `if` does not enclose this
        return 0
    return int(raw)      # 0 facts — no construct encloses this line

assert parse_port(None) == 0
assert parse_port('http') == 0
assert parse_port('8080') == 8080
```

Every line in `parse_port` costs at most 1, so the function's depth is 1. That
stays true however many guards you add.

## What each construct adds

One procedure finds what a construct contributes: **write the full answer to
"does this line run?" as a conjunction, delete the construct, and see which
propositions vanish.**

Every row below names a *body*, not a statement. One statement can hold several
bodies, and each is entered under a different condition. So an `if` and its
`else` get separate rows, and a `try` appears in three rows.

The last row records that an expression is not a construct at all. A
comprehension or a ternary is consumed inside the statement that holds it.

| Enclosing construct | The sentence it adds | Charge |
|---------------------|----------------------|--------|
| `if c:` body | "…and `c` held" | conjuncts of `c` |
| `else:` body of `if c:` | "…and `c` did not hold" | conjuncts of `not c` |
| `elif cₖ:` body | "…and every earlier test failed", then "…and `cₖ` held" | conjuncts of `not c₁` … `not cₖ₋₁` + conjuncts of `cₖ` |
| `for item in items:` body (and `async for`) | "…and `items` yielded another element, which is `item`" | 1 |
| `while c:` body | "…and `c` held at the top of this iteration" | conjuncts of `c` |
| `except SomeError:` body | "…and `SomeError` was raised in the `try` body" | 1 |
| `case Pattern:` body | "…and the subject matched `Pattern`" | 1 |
| `case Pattern if g:` body | "…and the subject matched `Pattern`, and `g` held" | 1 + conjuncts of `g` |
| `else` of a `for` / `while` | "…and the loop ended without `break`" | 1 |
| `else` of a `try` | "…and no exception was raised" | 1 |
| `with` body (and `async with`), `try` body, `finally` body | nothing vanishes — the body always runs | 0 |
| body of a nested `def` | replaces the conjunction with "…when it is called" | resets to 0 |
| expressions — comprehensions, ternaries, `and`/`or` outside a test | consumed inside the statement | 0 |

`elif` is the one row whose charge grows with its position. The reason is that
an `elif` is not a construct of its own. `elif c₂:` is an `else:` whose whole
body is `if c₂:`. So a branch is charged for the negation of every test above
it, and then for its own test.

Take the chain `if c₁:` / `elif c₂:` / `elif c₃:`:

1. The first body is entered under "`c₁`".
2. The second body is entered under "not `c₁`, and `c₂`".
3. The third body is entered under "not `c₁`, not `c₂`, and `c₃`".

Every further branch adds one more negation. This is exactly what writing the
nesting out by hand would give you. With single-proposition tests, the ninth
branch's body is charged 9. That is the number [Three questions, three
counts](#three-questions-three-counts) uses.

Sibling `if`s are different. They accumulate nothing, because none of them
encloses the next one ([Enclosure](#enclosure)).

`with` and `try` show the procedure most clearly. Delete the `with` and its
body still runs. Nothing decides whether control enters it, so the reader has
no second path to track.

Delete an `except` and its body stops running. So the fact is charged there —
on the handler, not on the `try`.

A nested `def` resets to 0. Its body runs when *it* is called, not under the
conditions that surround the `def`. Those surrounding conditions are not facts
that the reader of the inner function must hold.

## An `and` charges more than an `or`

This difference is not a rule of its own. It follows from the definition of
*conjunct*, applied to the body and then to the `else`.

The column below is what the `if` alone charges. The cost of a line inside that
block also adds whatever encloses the `if` itself:

| Entering | What the reader can rely on | Facts charged |
|----------|-----------------------------|---------------|
| body of `if a and b and c:` | `a`, `b`, `c` | 3 |
| body of `if a or b:` | only "`a` or `b`" | 1 |
| `else` of `if a and b and c:` | only "not all three held" | 1 |
| `else` of `if a or b:` | `not a`, `not b` (De Morgan) | 2 |
| body of `if (a or b) and c:` | "`a` or `b`", and `c` | 2 |

This matches what the code really asks of you. Inside an `and`, every conjunct
is available, and code usually uses all of them:

```python
def first_elements(candidates):
    found = []
    for child in candidates:  # its body costs 1
        if isinstance(child, list) and child and isinstance(child[0], int):
            found.append(child[0])  # this line costs 4
    return found

assert first_elements([[1, 2], [], 'xy', [None], [7]]) == [1, 7]
```

The `if` charges 3. `found.append(child[0])` costs 4, because the `for`
encloses it too. Reading that line uses all three propositions: `child` is a
list, it is non-empty, and its first element is an int.

Counting the *test* rather than its conjuncts would make the line cost 2, while
the reader holds 4.

Inside an `or`, only the disjunction survives — the single "`a` or `b`" claim:

```python
def usable_bodies(candidates):
    bodies = []
    for child in candidates:  # its body costs 1
        if not isinstance(child, list) or not child:
            continue  # this line costs 2 — the `if` charges 1, not 2
        bodies.append(child)  # this line costs 1 — the `if` charges 0
    return bodies

assert usable_bodies([[1], [], 'xy', [2, 3]]) == [[1], [2, 3]]
```

When you reach `continue`, you hold one fact from the `if` — "this candidate is
not a usable body list" — and one from the `for`. So the line costs 2.

The test joins two propositions, but those two form one disjunction. Counting
the two propositions instead would make the line cost 3, while the reader holds
2.

The line *after* the `continue` is where a guard and an `else` stop behaving
the same way.

`bodies.append(child)` costs 1, not 3. The `if` does not enclose that line, so
by [Enclosure](#enclosure) it charges the line nothing. The `for` is the only
construct left charging it.

Write the same test as an `else:` block instead, and that line moves inside the
block. There the failing side of the `or` is charged in full: "is a list"
**and** "non-empty". That is 2 facts by De Morgan, on top of the `for`'s 1, for
a cost of 3.

The reader learns the same two things either way. The guard is what keeps those
facts from being carried into every line below it. That is why an early return
is the fix for depth. Each statement after a guard is charged from the
enclosure the guard itself sat in. That is 1 here, and 0 in
[`parse_port`](#enclosure), which has no loop around it.

The reader still holds what a passed guard told them, while the model stops
charging it. The [stated approximations](#stated-approximations) below record
that.

## Three questions, three counts

Load depends on two things: the code, and the question you ask about it. The
code alone is not enough.

This is why one number cannot serve every limit. It is also why two limits that
look like they should agree are measuring different things.

| Question | Unit | Aggregation over the body |
|----------|------|---------------------------|
| **Q-enter** — under what circumstances does this line run? | a fact | maximum |
| **Q-read** — what must I hold to understand this function? | a step | sum |
| **Q-call** — what must I supply to call this? | a parameter | count of the signature |

The definition at the top of this page answers Q-enter.

Take a nine-branch `elif` chain with one statement per branch. It is 9 for
Q-enter and 18 for Q-read. The two numbers do not contradict each other. They
are `max` and `sum` over one table.

Flatten those nine branches into sibling guards and the pair becomes 1 and 18.
No earlier test encloses a later one, so Q-enter collapses. Q-read holds at 18,
because the same nine tests and nine returns are still there to walk.

A **step** is one statement the reader walks. Every statement is a step, with
two clauses:

- **Prose is not a step.** Prose is text placed in the source for the reader: a
  docstring, or any plain string literal alone on a line. `'a note'` and `# a
  note` are the same prose in different punctuation. A comment is not a
  statement at all. So charging the quoted form would make the count depend on
  which punctuation the author chose.
- **A nested definition is one step.** Its name discharges its body, so the
  reader holds the name. The body is measured on its own, from zero.

The count asks nothing beyond that:

- It does not ask what a statement does when it runs, so `pass` is a step.
- It does not ask whether a later line depends on it, so the `return` that ends
  a function is a step even though nothing follows it.

Prose is also a *constant*, and that is what keeps an f-string out of the prose
clause however the f-string is written. An f-string computes its text when it
runs, so `f'{name} was seen'` is a step. So is `f'a note'`: a reader
establishes that it interpolates nothing only by reading it.

### The units differ, and neither count approximates the other

A fact and a step are different things. So the same syntax can be worth 3 to
one question and 1 to another. A conjunction is the clearest case:

```python
def count_ready(rows, verbose, retries):
    ready = verbose and retries and rows
    if ready:
        return len(rows)
    return 0


assert count_ready([1, 2], True, 1) == 2
assert count_ready([], True, 1) == 0
```

`ready = verbose and retries and rows` is three propositions and one step.
Nothing is double-counted and nothing is lost.

The reason is the difference between a *result* and a *gate*. A conjunction
written as a result is consumed by the statement it belongs to. A conjunction
written as a gate is held across everything the gate encloses.
[Discharge](#discharge-why-extraction-is-always-the-fix) below turns this
difference into a technique.

Inline the condition into the `if`, and Q-enter rises from 1 to 3 while Q-read
falls from 4 to 3. That is a real trade between the two questions, not an
inconsistency between two counts. It is why one number cannot decide both.

Discharge applies to Q-read as well, in Q-read's own unit. The
nested-definition clause above is where it does so. However many steps stand
inside a nested definition, the reader holds the name. They read what the name
names only when the name is not enough.

The named body is then measured as a body of its own, from zero. That is the
same reset Q-enter makes at a nested `def`.

## Two questions about a class

A class has two kinds of reader, and each one asks a question that the three
questions above do not ask:

- A **user** creates an object and calls its methods.
- A **maintainer** reads one method to understand or change it.

| Question | Reader | Unit | Aggregation |
|----------|--------|------|-------------|
| **Q-use** — what must I know to use this class? | a user | a public name | count over the class |
| **Q-state** — what must I hold as input to understand this method? | a maintainer | an input: a parameter, or an instance member the method reads | count per method |

Both sections below measure this class:

```python
SHIPPING = 5


class Invoice:
    def __init__(self, prices, customer):
        self.prices = prices
        self.customer = customer
        self.shipping = SHIPPING

    def total(self, discount):
        return sum(self.prices) + self.shipping - discount

    def greeting(self):
        return f'Dear {self.customer}'


invoice = Invoice([10, 20], 'Ada')
assert invoice.total(3) == 32
assert invoice.greeting() == 'Dear Ada'
```

### Instance member and constant

A member is either an instance member or a constant:

- An **instance member** takes its value from a parameter of the constructor,
  or from another instance member. Its value differs from one object to
  another. `prices` and `customer` are instance members.
- A **constant** has a value that the source code fixes. The value is the same
  for every object. `shipping` is a constant.

Where the value comes from decides the kind, not where the member is declared.
A name assigned in the class body is a constant, unless the constructor takes
it as a parameter. A dataclass field and a `NamedTuple` field are such
parameters, so they are instance members even with a default value:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    parameter_count: int = 5  # a field: the constructor takes it


assert Limits().parameter_count == 5
assert Limits(parameter_count=7).parameter_count == 7
```

Constant here means that the source code fixes the value. A value that the
constructor receives also never changes during the object's life, but it is an
instance member.

A constant can move to module level without changing any caller. So a reader
holds it the way they hold any other module-level name, and the class adds
nothing to it.

### Q-state: an instance member is a hidden parameter

A function receives every input through its signature, so Q-call sees all of
them. A method also reads instance members, and its signature does not show
them. The reader of the method must still know what each one holds.

So Q-state counts the inputs of one method: its parameters, plus the instance
members it reads directly. The object itself (`self`) is not counted, as Q-call
does not count it.

| Method | Parameters | Instance members read | Q-state |
|--------|------------|-----------------------|---------|
| `total` | `discount` | `prices` | 2 (`shipping` is a constant) |
| `greeting` | none | `customer` | 1 |

Three rules complete the count:

- **A call to another method is a name.** `self.subtotal()` discharges what
  `subtotal` reads. Those members are counted in `subtotal`, not in its
  caller.
- **The count is per method, not per class.** A member that a method does not
  read costs that method's reader nothing. So the number of members in a class
  is not a limit of its own.
- **Q-state shares the unit of Q-call.** A parameter and an instance member are
  both an input that the reader must hold. So the limit on parameters is the
  limit on inputs, and the guideline sets no second number. For a function that
  is not a method, Q-state and Q-call give the same count.

### Q-use: the names a class offers its user

Q-use counts the public names of a class: each method and each member that the
class offers to a user as its interface. A name marked as private is not
counted. The mark is the language's own privacy keyword where the language has
one, and its naming convention where it does not, such as a leading underscore
in Python. A Python user can still reach `_total`, but the underscore tells
them not to depend on it, so they need not know it. The constructor's
parameters are not counted, because Q-call measures them.

`Invoice` has a Q-use of 5: `prices`, `customer`, `shipping`, `total` and
`greeting`.

Q-use has no limit. No rule on this page gives a number for it, so a limit
would only be a stated number with no derivation.

### A class body has no step count

Q-read is not asked about a class body. Where a class is defined, it costs one
step for its name, like any nested definition. Each method is then measured as
a function body of its own, from zero. The class body as a whole has no count,
because a reader reads one method at a time and holds the class by its name.

## Discharge: why extraction is always the fix

A name stands in for the facts it summarizes. This is the mechanism behind
every "extract a helper" fix in this guideline:

```python
def is_eligible(user):
    return user['active'] and user['age'] >= 18 and not user['banned']


def enroll(user):
    if is_eligible(user):  # its body costs 1 fact: "the user is eligible"
        return 'enrolled'
    return 'rejected'


assert enroll({'active': True, 'age': 20, 'banned': False}) == 'enrolled'
assert enroll({'active': True, 'age': 16, 'banned': False}) == 'rejected'
```

Written inline, `if user['active'] and user['age'] >= 18 and not
user['banned']:` would charge its body 3. Behind the name it charges 1.

Note also that `is_eligible` itself has depth 0. Its conjunction is *consumed*
by the `return` rather than held across a block. That is why a compound
expression charges nothing when it is the result instead of the gate.

Discharge is what makes a well-named single-purpose function O(1) to a caller.

It also predicts when discharge **fails**. A vague name forces the reader to
open the function and derive the facts again. At that point the extraction
bought nothing. That is the reason imprecise names and generic verb prefixes
are treated as defects and not as style.

## Stated approximations

This definition exists to correct silent undercharging. So it must record its
own undercharges.

1. **A `match` charges 1 per case, however many cases there are.** Every case
   tests one shared subject against structural patterns. The reader holds "the
   subject looks like this" and checks exclusivity by comparing shapes. A long
   `elif` chain demands more, because it makes the reader re-read arbitrary
   predicates instead.

   There is a place where this undercharges. When a later pattern is a
   superset of an earlier one, the reader *does* need the earlier negations.

   The approximation covers **pattern exclusivity across cases only**. A case
   *guard* is not part of the shape. It is an arbitrary predicate on the bound
   names, so the deletion procedure charges it directly: remove the guard and
   the body would run on the pattern alone. A guard contributes its conjuncts,
   and it inherits the `and`/`or` difference for free.

   A flat, constant charge for a guard would open a loophole. You could park
   three conjuncts in a case guard for free, while the equivalent `if` pays for
   them.

2. **Chained comparisons count as one proposition.** `0 < value < 10` is short
   for `0 < value and value < 10`, so strictly it is 2. It is charged 1 because
   it reads as a single range claim.

3. **A failed earlier test is charged 0 by Q-enter.** Take `if a: return 1` /
   `if b: return 2` / and so on. Each successive test carries the accumulated
   knowledge that every earlier test failed, and a reader does carry it.

   But no earlier `if` *encloses* a later one. So each body is charged its own
   test's conjuncts alone, and the depth stays 1 however long the chain grows.
   Q-read is the question that pushes back on that shape, by counting the
   steps.

   A line after a *passed* guard is the same undercharge seen from the other
   side. Reaching `bodies.append(child)` in
   [`usable_bodies`](#an-and-charges-more-than-an-or) tells the reader that
   `child` is a non-empty list, and the line relies on both halves. It appends
   `child` as a list, and the non-empty half is what separates the candidates
   it collects from the `[]` it skips.

   The guard encloses nothing. So the model charges those 0, and the line keeps
   the `for`'s 1 alone.
