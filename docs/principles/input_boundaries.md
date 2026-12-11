# Input Boundaries: Untyped Data into Typed Code

Typed code works on values whose types are known before the program runs. A
value that comes from outside the program — a file, a network response, an
environment variable, a command-line argument, a library without type
annotations — has no type the code can rely on. An **input boundary** is the
one place where such a value enters typed code. At that place, a **parser**
either converts the value to one specific type or rejects it. Every function
behind the boundary receives only the converted value.

## Three Properties Change at the Boundary

Three different properties of a value change at an input boundary. They often
change at the same line of code, but they are different properties, and each
needs its own treatment.

- **Effects.** Reading a file or a socket is an effect: its result depends on
  the world outside the program. Converting the value that was read is not an
  effect. Functional programming keeps effects out of pure functions and makes
  them explicit where they occur [Wadler 1992]. So the read is one thin
  function, and the parser is a separate pure function that receives the read
  value as an argument and can be tested without a file.
- **Type certainty.** The value that was read carries no static type that
  describes it. `json.loads` returns a value the type checker knows nothing
  about. The parser annotates its parameter as `object`, the type that states
  "any value, not yet inspected". `Any` is the wrong annotation here: `Any`
  turns type checking off for the value, while `object` forces the code to
  inspect the value before it uses it.
- **Trust.** A value from outside can be malformed or hostile. The parser must
  check the whole value and reject it when it is invalid. It must not pass an
  invalid value onward, and it must not replace an invalid value with a default:
  both let invalid input reach code that assumes valid input
  [Momot et al. 2016].

## Parsing Is Not Type Dispatch

[Function Design](./function_design.md#accept-specific-types-no-type-based-dispatch)
forbids **type dispatch**: one function accepts several meaningful input types
and gives different behavior or results per type. A parser also inspects
runtime types, but it is a different kind of function. The deciding question
is: **does every path end in the same output type, or in an error?**

- A **parser** takes a parameter annotated `object`. Every path either returns
  a value of one single output type or raises an error. Its callers see one
  contract: "give me any value; get back a `T` or an error".
- A **type dispatcher** takes a parameter that is a union of known, meaningful
  types, such as a list or a dict. Each type takes its own path to its own
  result. Its callers must know every branch to know what they get.

A type test inside a parser narrows the static type of the value on the path
after the test: after `isinstance(value, int)` succeeds, the value is an `int`
on that path. This is a standard type-system mechanism, *occurrence typing*,
which assigns a variable a more precise type at each occurrence from the
predicates tested before it [Tobin-Hochstadt and Felleisen 2010]. A type
checker uses the narrowed type to check the code after the test. The parser
uses this mechanism to prove one output type; it does not use it to choose
between behaviors.

**A parser — every path returns `int` or raises:**

```python
def parse_integer_field(value: object, field_name: str) -> int:
    # bool is a subclass of int, so reject it before the int check.
    if isinstance(value, bool):
        raise ValueError(f"{field_name} is not an integer: {value!r}")
    if isinstance(value, int):
        return value
    if not isinstance(value, str):
        raise ValueError(f"{field_name} is not an integer: {value!r}")
    return int(value)


import json

assert parse_integer_field(json.loads("7"), "count") == 7
assert parse_integer_field(json.loads('"7"'), "count") == 7
for invalid_text in ("true", "0.9", "null", "[7]"):
    try:
        parse_integer_field(json.loads(invalid_text), "count")
    except ValueError:
        pass
    else:
        raise AssertionError(f"accepted {invalid_text}")
```

**A shape check at the boundary — the value is rejected or becomes one type:**

```python
import json
from typing import NamedTuple


class Measurement(NamedTuple):
    sensor: str
    reading: float


def parse_measurement(value: object) -> Measurement:
    if not isinstance(value, dict):
        raise ValueError(f"a measurement is not an object: {value!r}")
    sensor = value.get("sensor")
    reading = value.get("reading")
    if not isinstance(sensor, str):
        raise ValueError(f"sensor is not a string: {sensor!r}")
    if not isinstance(reading, (int, float)) or isinstance(reading, bool):
        raise ValueError(f"reading is not a number: {reading!r}")
    return Measurement(sensor, float(reading))


def parse_measurements(value: object) -> tuple[Measurement, ...]:
    if not isinstance(value, list):
        raise ValueError(f"measurements are not a list: {value!r}")
    return tuple(parse_measurement(item) for item in value)


text = '[{"sensor": "a", "reading": 1.5}, {"sensor": "b", "reading": 2}]'
assert parse_measurements(json.loads(text)) == (
    Measurement("a", 1.5),
    Measurement("b", 2.0),
)
try:
    parse_measurements(json.loads('{"sensor": "a"}'))
except ValueError:
    pass
else:
    raise AssertionError("accepted an object where a list is required")
```

**Type dispatch — still a violation, because each type gets its own result:**

```python
def average(data):
    if isinstance(data, list):
        return sum(data) / len(data)
    elif isinstance(data, dict):
        return sum(data.values()) / len(data)


assert average([2, 4, 6]) == 4
assert average({"a": 2, "b": 4}) == 3
```

`average` is split into one function per type, and each caller converts its
data first. `parse_integer_field` and `parse_measurements` cannot be split this
way, because they have only one output type to begin with.

## Why the Check Belongs at the Boundary

Function Design puts type conversion in the caller. At an input boundary,
the caller has no more type information than the parser: it holds the same
uninspected `object` that `json.loads` returned. There is no outer layer to
move the check to. The parser *is* the conversion that every function behind
it relies on.

Research on programs that mix typed and untyped code reaches the same
placement. When an untyped value flows into typed code, a runtime check is
inserted at the point where the value crosses into the typed part
[Tobin-Hochstadt and Felleisen 2006; Findler and Felleisen 2002]. With those
checks in place, a failure is always attributed to the less precisely typed
side of the boundary: the typed side cannot be blamed [Wadler and Findler
2009]. The parser described here is that check, written by hand.

## Parse Once, Before Processing

All checks for one input happen in the parser, before any other code uses the
input. Code behind the boundary never inspects the type or shape of the value
again: its parameter types already state what the parser proved.

The opposite practice has a name in input-handling security: **shotgun
parsing**, where parsing and input-validating code is mixed with and spread
across processing code [Momot et al. 2016]. A program built this way processes
part of an invalid input before a later check rejects it, so its state after
the rejection is hard to predict. The parts of a program that handle input act
together as a recognizer of valid input [Sassaman et al. 2013]; when those
parts sit in one parser, the recognizer is one function that can be read and
tested.

## The Boundary Lives in One Module

The format of external data is a design decision that changes independently of
the rest of the program: a field is renamed, a file format gains a version. A
decision that is likely to change belongs inside one module, hidden from the
modules that use its result [Parnas 1972]. Domain-Driven Design states the same
structure for models owned by another system: one translating layer converts
the external model into the program's own model, so the external model does not
spread into the program [Evans 2003].

So the read and the parser for one external format sit in one module. The rest
of the program imports the parsed type, such as `Measurement`, and never sees
the raw JSON. When the keys of the external data are themselves runtime data,
the parsed type is a precisely annotated mapping instead of a record; see
[Data Shapes](./data_shapes.md#when-a-map-is-the-right-choice).

## References

- Evans, E. (2003). *Domain-Driven Design: Tackling Complexity in the Heart of
  Software.* Addison-Wesley. ISBN 978-0-321-12521-7. Part IV, "Anticorruption
  Layer".
- Findler, R. B., and Felleisen, M. (2002). Contracts for higher-order
  functions. In *Proceedings of the 7th ACM SIGPLAN International Conference on
  Functional Programming (ICFP '02)*, 48–59.
  [doi:10.1145/581478.581484](https://doi.org/10.1145/581478.581484)
- Momot, F., Bratus, S., Hallberg, S. M., and Patterson, M. L. (2016). The
  Seven Turrets of Babel: A Taxonomy of LangSec Errors and How to Expunge Them.
  In *2016 IEEE Cybersecurity Development (SecDev)*, 45–52.
  [doi:10.1109/SecDev.2016.019](https://doi.org/10.1109/SecDev.2016.019)
- Parnas, D. L. (1972). On the criteria to be used in decomposing systems into
  modules. *Communications of the ACM*, 15(12), 1053–1058.
  [doi:10.1145/361598.361623](https://doi.org/10.1145/361598.361623)
- Sassaman, L., Patterson, M. L., Bratus, S., and Locasto, M. E. (2013).
  Security Applications of Formal Language Theory. *IEEE Systems Journal*,
  7(3), 489–500.
  [doi:10.1109/JSYST.2012.2222000](https://doi.org/10.1109/JSYST.2012.2222000)
- Tobin-Hochstadt, S., and Felleisen, M. (2006). Interlanguage migration: from
  scripts to programs. In *Companion to the 21st ACM SIGPLAN Conference on
  Object-Oriented Programming Systems, Languages, and Applications (OOPSLA '06),
  Dynamic Languages Symposium*, 964–974.
  [doi:10.1145/1176617.1176755](https://doi.org/10.1145/1176617.1176755)
- Tobin-Hochstadt, S., and Felleisen, M. (2010). Logical types for untyped
  languages. In *Proceedings of the 15th ACM SIGPLAN International Conference
  on Functional Programming (ICFP '10)*, 117–128.
  [doi:10.1145/1863543.1863561](https://doi.org/10.1145/1863543.1863561)
- Wadler, P. (1992). The essence of functional programming. In *Proceedings of
  the 19th ACM SIGPLAN-SIGACT Symposium on Principles of Programming Languages
  (POPL '92)*, 1–14.
  [doi:10.1145/143165.143169](https://doi.org/10.1145/143165.143169)
- Wadler, P., and Findler, R. B. (2009). Well-Typed Programs Can't Be Blamed.
  In *Programming Languages and Systems (ESOP 2009)*, Lecture Notes in Computer
  Science 5502, 1–16.
  [doi:10.1007/978-3-642-00590-9_1](https://doi.org/10.1007/978-3-642-00590-9_1)
