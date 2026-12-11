# State Modeling

A program is always in one of many possible states. Each state a value can
hold is a case that a reader must think about, and each place that can change
the value is a place the reader must check. This page explains how code keeps
the number of states close to the number of states that have a meaning.

The page has four rules. Each rule has its own section below:

- **Use one closed set of states.** The type of a value allows exactly the
  states that exist, and no more.
- **Declare that a value cannot change.** A record is frozen, and every field
  type is immutable. A function changes only the objects it created itself.
- **Produce a new value for each state change.** The call site then shows
  every change.
- **Handle every member of a closed set,** and let the type checker prove it.

## Counting States

The number of states a value can be in is the product of two counts:

- **Value space.** The type of a value decides which values it can hold.
- **Time axis.** Each place in the code that can change the value is one more
  point in time where its state can be different.

A small type and a value that never changes give the smallest product. A wide
type and a value that any code can change give the largest.

### Value space: an open type allows states that mean nothing

A **closed set** is a type whose values are listed, one by one, in the code: a
`Literal` type or an enumeration. An **open type** is a type such as `str` or
`int`, whose values the code does not list.

Take an article that is a draft, in review, or published. As a `str`, the
status allows every string. The code handles three of them, and every other
string is a state that no branch handles. As a closed set, the status allows
exactly the three states that exist:

```python
from typing import Literal, get_args

Status = Literal["draft", "reviewing", "published"]

assert get_args(Status) == ("draft", "reviewing", "published")
```

Several flags that encode one state have the same problem. Three `bool` fields
`is_draft`, `is_reviewing` and `is_published` allow eight combinations. Only
the three combinations with exactly one `True` have a meaning:

```python
from itertools import product

flag_combinations = list(product([False, True], repeat=3))
meaningful_combinations = [
    flags for flags in flag_combinations if sum(flags) == 1
]

assert len(flag_combinations) == 8
assert len(meaningful_combinations) == 3
```

Several `X | None` fields that hold the data of different states behave in
the same way: every combination of present and absent fields is a legal value,
and most of the combinations mean nothing. One record type per state, and a
union of those types, allows only the combinations that exist.

[Data Shapes](./data_shapes.md#the-size-of-the-state-space) counts the state
space of a record against a `dict` with the same argument. This page applies
it to the values that tell which state a thing is in.

### Time axis: close it by declaration

A value that can change has a different state at different points in time. To
know the state at one line, the reader must find every write that can run
before that line.

A **frozen record** is a record whose fields cannot be rebound after
construction. When the record is frozen and every field type is immutable, no
write exists, so the reader has nothing to search for. The declaration states
this once, and the type checker or the run time rejects every write:

```python
import dataclasses
from dataclasses import dataclass


@dataclass(frozen=True)
class Article:
    title: str
    tags: tuple[str, ...]


article = Article(title="Plan", tags=("design",))

try:
    article.title = "Other"  # type: ignore[misc]
    rejected = False
except dataclasses.FrozenInstanceError:
    rejected = True
assert rejected
```

Freezing the record is not enough when a field has a mutable type. The record
cannot rebind the field, but the object in the field still changes:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class LooseArticle:
    title: str
    tags: list[str]


loose_article = LooseArticle(title="Plan", tags=["design"])
loose_article.tags.append("urgent")  # frozen=True does not reach into the list

assert loose_article.tags == ["design", "urgent"]
```

A `tuple` field closes this gap: a `tuple` has no method that changes it.

A function may still change an object that it created itself, as long as the
object never leaves the function: the function does not return it, store it
outside itself, or capture it in a closure that it returns. Then no other
code holds a reference to the object, and its state ends at `return`, so the
reader finds every change inside one function body. `collect_tags` returns a
`tuple` copy, so its list stays inside the function:

```python
def collect_tags(lines: tuple[str, ...]) -> tuple[str, ...]:
    tags: list[str] = []  # only this function holds the list
    for line in lines:
        if line.startswith("#"):
            tags.append(line.removeprefix("#"))
    return tuple(tags)  # a copy leaves the function; the list does not


assert collect_tags(("#design", "text", "#urgent")) == ("design", "urgent")
```

## A State Change Is a New Value

When a value cannot change, a state change produces a new value. The call site
`new_state = transition(old_state)` then shows the change: the reader sees
which value is the old state and which value is the new state. A method that
changes its object in place hides the same change behind a call that returns
nothing.

`dataclasses.replace` builds the new value from the old one. The old value
stays as it was:

```python
import dataclasses
from dataclasses import dataclass


@dataclass(frozen=True)
class Article:
    title: str
    tags: tuple[str, ...]


draft = Article(title="Plan", tags=("design",))
renamed = dataclasses.replace(draft, title="Final plan")

assert renamed.title == "Final plan"
assert draft.title == "Plan"
```

The same rule applies to the arguments of a function:
[Return New Values Instead of Modifying Arguments](./function_design.md#return-new-values-instead-of-modifying-arguments).

## Handle Every Member of a Closed Set

Code that branches over a closed set must handle every member. When a new
member is added later, each branch that does not handle it is a bug, and the
bug shows only at run time, often far from the place that added the member.

The type checker can find each such branch, but only if the code asks it to.
After the last handled member, `assert_never` states that no value is left. If
a member is not handled, the type checker reports that a value is left:

```python
from typing import Literal, assert_never

Status = Literal["draft", "reviewing", "published"]


def status_label(status: Status) -> str:
    match status:
        case "draft":
            return "Draft"
        case "reviewing":
            return "In review"
        case "published":
            return "Live"
        case _ as unreachable:
            assert_never(unreachable)


def incomplete_status_label(status: Status) -> str:
    match status:
        case "draft":
            return "Draft"
        case "reviewing":
            return "In review"
        case _ as unreachable:
            # The type checker reports "published" here; the ignore marks
            # that report.
            assert_never(unreachable)  # type: ignore[arg-type]


assert status_label("published") == "Live"
try:
    incomplete_status_label("published")
    failed = False
except AssertionError:
    failed = True
assert failed
```

A final branch that returns a default value, or that raises an error, handles
the new member without a report. The type checker then has nothing to say, and
the missing case shows only when the program runs.

## One Type per State

A state can forbid an action: a published article cannot be sent to review
again. When one type holds every state, the function that sends an article to
review must check the state in its body, and the allowed state is hidden from
its signature.

With one type per state, the signature states the allowed state. The function
accepts only the type of that state, so a call with another state is a type
error, and the illegal call cannot be written:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Draft:
    title: str


@dataclass(frozen=True)
class InReview:
    title: str
    reviewer: str


@dataclass(frozen=True)
class Published:
    title: str
    url: str


Article = Draft | InReview | Published


def send_to_review(article: Draft, reviewer: str) -> InReview:
    return InReview(title=article.title, reviewer=reviewer)


in_review = send_to_review(Draft(title="Plan"), reviewer="Kai")
assert in_review.reviewer == "Kai"
```

`send_to_review` has no branch for `Published`, because its signature does not
admit one. [Specification SSoT](./specification_ssot.md#example-2-legal-states-only-make-illegal-states-unrepresentable)
shows the same idea from the other side: a field that only one state needs
exists only on that state's type.

## State Outside Every Call

Some state lives outside every function call: an object bound at module level
and changed later, a name rebound through `global` or `nonlocal`, or a mutable
default value of a parameter. This state has no owner and no end. It lives as
long as the program runs. Every function that can reach it is a place that can
change it, and no signature shows that dependency.

The result is a function whose output depends on earlier calls, although its
arguments are the same:

```python
greeted_names: list[str] = []  # one list for the whole run


def greet(name: str) -> str:
    greeted_names.append(name)
    return f"Hello {name} (visitor {len(greeted_names)})"


assert greet("Ada") == "Hello Ada (visitor 1)"
assert greet("Ada") == "Hello Ada (visitor 2)"
```

A mutable default value is the same problem in a smaller scope. Python
evaluates the default once, so every call shares one list:

```python
def append_line(line: str, lines: list[str] = []) -> list[str]:
    lines.append(line)
    return lines


assert append_line("first") == ["first"]
assert append_line("second") == ["first", "second"]
```

A value that changes is passed as an explicit argument, and the changed value
is returned. A module-level value that never changes uses an immutable type,
such as `tuple` or `frozenset`.

## Why: Each State Is a Case the Reader Considers

To understand a line, a reader must know which values reach it. Each state
that a value can hold is one more case: the reader must either confirm that
the line handles it, or confirm that it cannot occur. A closed set, a frozen
record and a new value for each change all remove cases the reader would
otherwise have to check.

[Cognitive Load](./cognitive_load.md) counts a different quantity. It counts
the facts a reader must hold to know that a line runs. This page counts the
values that one such fact can take. The two counts are independent: a line enclosed by
few facts is still hard to read when each fact can take many values.
