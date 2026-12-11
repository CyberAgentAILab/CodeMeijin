# Rule Registry Schema

The **rule registry** holds this guideline's rule set as data. It has two
layers, and both sit under `rules/` at the repository root.

`rules/quality_rules.json` holds the **general rule**. It stores one entry per
smell, and each entry carries:

- the smell's ID,
- its status,
- the name its heading shows,
- its severity,
- the one sentence that states the rule,
- the quantity that sentence measures,
- the parameters that quantity takes,
- the one sentence that states how to fix a violation,
- the transformations that fix it.

The general layer names no language, and a rule sentence carries no number.

`rules/python.json` and `rules/typescript.json` hold the **derivation** for one
language. Each file carries:

- the paths that language governs,
- the rules it adopts,
- the IDs its checker reports,
- a value for every parameter of those rules,
- the example files for each ID,
- the language conventions that carry no ID.

`rules/` also holds prose that a generated rule document copies in as it is:
`checklist_prose.md`, and an optional `<language>_prose.md`. These files hold
the paragraphs and tables that no registry field holds.

`rules/` belongs to no language, so it sits at the repository root instead of
inside a package. A repository that copies this guideline into itself then
receives the rule set as data, not only as prose.

## How to read the examples on this page

Every Python example on this page runs. `pytest-codeblocks` executes them in
continuous integration, so an example that stopped matching the schema module
fails the build. An example is therefore a test, and not only an
illustration.

The examples build small registries inline, instead of reading the files in
`rules/`. A small registry fits on one screen, and the real rule set is the
registry files' business rather than this page's. Where an example needs a
second language, it uses a made-up path glob, so that no example on this page
asserts which languages the guideline covers.

## Where the schema is

`spec/rule_registry.py` is the registry's **normative schema** — the artifact
that decides whether an entry is valid. It holds one type per kind of entry,
one constructor per type, and one rejection sentence per defect.

A loader must accept exactly what those constructors accept, and it must
reject exactly what they reject. Where a loader and that module disagree, the
module is right.

Two decision tables in `spec/registry_validation_cases/` fix the verdicts the
module must reach:

- `spec/registry_validation_cases/smell_entry_cases.json` — one case per
  candidate **smell entry**.
- `spec/registry_validation_cases/language_file_cases.json` — one case per
  candidate **language file**.

**This page holds the reasoning.** It explains why the rule set is data, why
the reference between the two layers runs in one direction, what each member
means, and which rules a declaration cannot reach.

This page states no rule that the module states. Each rule lives in one place
only, and a page that repeated a rule could drift away from it. The examples
here therefore *call* the module rather than restate it: each one shows the
module reaching a verdict, and the module stays the only place the verdict is
written down.

## Why the schema is a declaration

Someone must copy a schema written as sentences by hand before anything checks
it: once into the loader, and again into the loader's tests. Two hand copies of
one sentence can disagree with the sentence, and with each other.

A declaration is different, because a type checker reads it. The schema is then
an **oracle** — a statement of the right answer that the code under test does
not supply. A schema derived from the loader instead would turn every test of
the loader into a check of the code against itself. This guideline calls that
defect
[SMELL-H12](../smells/SMELL-H12.md).

The form follows [Specification SSoT](../principles/specification_ssot.md),
which ranks a type above a contract, a contract above a property, and a
property above a list of cases. This schema uses all three of the higher
forms:

- A registry entry is a shape, so the shape is a **type**.
- The combinations of present and absent members are finite, so they are a
  **decision table**.
- The laws that must hold for every language file are **contracts**.

### What the types do that prose cannot

A declaration cannot even express four defects, so nothing rejects them and
nothing needs to:

- **A status outside the vocabulary.** A smell entry is the union
  `ActiveSmell | RetiredSmell`. A third state means a third member, added on
  purpose. The type checker then tells every **consumer** — every program that
  reads the registry — that matches on the union that it has one more case to
  answer. No entry carries a `status` member, so no entry can disagree with its
  own shape.
- **A member that its status forbids.** `ActiveSmell` declares no `retired_in`,
  and `RetiredSmell` declares no `rule`. Nothing can build a retired entry that
  states a rule. There is no field to hold it, so there is no value to reject.
- **A severity that contradicts its ID.** The letter in a smell ID *is* the
  severity, so `severity_of` computes the severity from the ID and no member
  stores it. The file still carries a `severity` field for a human reader, and
  the constructor rejects a file whose field disagrees with the letter. Once
  the entry is built, the contradiction has nowhere to live.
- **A measure without a parameter.** `MeasuredQuantity` holds the measure and
  its parameters together. "Both present, or both absent" is therefore one
  optional member, not a rule that links two members. Neither half decides
  anything alone: a quantity that is compared against nothing reaches no
  verdict, and a number means nothing until a reader knows what it counts.

The third of those is the easiest one to see running. `severity_of` reads the
letter, and `smell_entry_of` refuses a file whose `severity` field says
something else:

```python
import pytest

from spec.rule_registry import (
    RegistryRejection,
    SmellId,
    severity_of,
    smell_entry_of,
)

assert severity_of(SmellId("SMELL-C4")) == "CRITICAL"
assert severity_of(SmellId("SMELL-H1")) == "HIGH"
assert severity_of(SmellId("SMELL-M6")) == "MEDIUM"

with pytest.raises(RegistryRejection):
    smell_entry_of("SMELL-H1", {
        "status": "active",
        "name": "Excessive Arguments",
        "severity": "MEDIUM",
        "rule": "A function takes too many parameters.",
        "fix": "Split the function by responsibility.",
    })
```

The file above is rejected while it is being read. After that point the
question cannot come back, because the entry that reaches a consumer holds no
`severity` member at all.

## Why the rule set is data

Each rule exists once, as one registry entry. Every place that shows the rule
quotes that entry: a checklist row, a taxonomy trigger, the fix reference in a
report. This page calls each such place a **rendering** of the rule. Two
renderings of one rule therefore cannot disagree, and changing a rule is an
edit to one file.

Two results follow, and they shape the schema:

- **The registry holds the rule sentence, not only the ID.** With an ID alone,
  each rendering could word the rule its own way.
- **No code lives in the registry.** An example is a path to a real `.py` or
  `.ts` file, because a file can be run and a JSON string cannot.

## Why the reference runs one way

A language file names the rules it adopts. The general layer names no
language, holds no list of languages, and reads nothing in `rules/python.json`.
Every reference between the two layers therefore runs from a language to the
general rule, and never back.

The documentation follows the same one-way rule, where a smell may reference a
principle and a principle may not reference a smell. A foundation that points
at what is built on it stops being readable on its own, and stops being
extensible without an edit to it. Adding a language here is one new file, with
no edit to `quality_rules.json`.

The direction also decides where a language-dependent fact lives. Two such
facts are:

- **The number.** A rule's **unit** is the quantity it counts, and the unit
  belongs to the rule. A rule's **number** is the value that quantity must not
  exceed, and the number belongs to the language that enforces it, because
  languages differ in what one unit costs a reader.
- **The scope.** Whether a rule governs a language at all is a fact about that
  language: a rule about type annotations governs a language whose annotations
  are optional. So the language adopts the rule, and the rule does not list its
  languages.

The general layer therefore names the measure and declares its parameters, and
a language file supplies one value per parameter and nothing else.
`LanguageFile` declares no member that names a measure, and an unrecognised
member is rejected, so a language cannot swap in a quantity of its own.

A checker that computes another quantity does not enforce the same rule at a
different number — it enforces a different rule. A language lists an ID among
the rules its checker reports only where that checker computes the ID's
measure.

### The one exception, and what it costs

One check breaks the direction, and its signature shows this. Nothing can
decide whether a rule sentence names a language by reading the sentence alone,
because the forbidden names are the languages that the registry holds a file
for.

So `reject_a_sentence_naming_a_language` takes that set of languages as an
argument and runs across both layers, rather than inside the general layer's
constructor. The general layer stays readable on its own, and the one check
that reads both layers says so in its signature.

## The two layers

### The general layer

`rules/quality_rules.json` is a JSON object with two keys. `smells` maps a
smell ID to its entry, and `transformations` maps a transformation ID to its
entry. The two families share one file because they reference each other: a
smell names the transformations that fix it.

```json
{
  "smells": {
    "SMELL-H1": {
      "status": "active",
      "name": "Excessive Arguments",
      "severity": "HIGH",
      "rule": "A function takes more than {parameter_limit} parameters.",
      "fix": "Split the function by responsibility.",
      "measure": "parameters_in_signature",
      "parameters": {"parameter_limit": "positive_integer"},
      "fix_ref": ["T14"]
    },
    "SMELL-C4": {
      "status": "active",
      "name": "Deep Call Chain",
      "severity": "CRITICAL",
      "rule": "A call chain reaches actual work through three or more project-level calls that add no value.",
      "fix": "Flatten the chain into one orchestrator that calls the utility functions directly.",
      "fix_ref": ["T4"]
    }
  },
  "transformations": {
    "T14": {
      "name": "Function Decomposition by Responsibility",
      "trigger": "A function takes more parameters than its limit"
    },
    "T4": {
      "name": "Call Chain Flattening",
      "trigger": "A call chain delegates without adding value"
    }
  }
}
```

The letter in a smell ID repeats the severity, as `severity_of` shows above.
`SMELL_ID_PATTERN` and `TRANSFORMATION_ID_PATTERN` in the schema module state
the two ID formats.

The two smells above differ in one way worth naming. `SMELL-H1` counts
something, so it carries a `measure` and the `parameters` that measure is
compared against. `SMELL-C4` rests on a judgement instead, so it carries
neither.

A consumer receives the entry as a record. What the record leaves out matters
as much as what it holds:

```python
from spec.rule_registry import ActiveSmell, RetiredSmell, severity_of

assert ActiveSmell._fields == (
    "smell_id", "name", "rule", "quantity", "fix", "fix_ref"
)
assert RetiredSmell._fields == ("smell_id", "retired_in", "absorbed_by")
```

### The derived layer

There is one file per language, named after it. `rules/python.json` holds the
Python derivation, and the set of languages is the set of those files. The file
name is the language, so no member inside the file repeats it — a member that
repeated it could disagree with it.

```json
{
  "paths": ["**/*.py"],
  "required_rules": ["SMELL-H1", "SMELL-C4", "SMELL-M6"],
  "checked_rules": ["SMELL-H1", "SMELL-C4"],
  "parameters": {
    "SMELL-H1": {"parameter_limit": 5}
  },
  "examples": {
    "SMELL-H1": [
      "examples/quality-analysis/smell_h1_excessive_parameters/violation_six_positional.py",
      "examples/quality-analysis/smell_h1_excessive_parameters/compliant_six_positional.py"
    ],
    "SMELL-C4": [
      "examples/quality-analysis/smell_c4_delegation_chain/violation_chain_of_three.py",
      "examples/quality-analysis/smell_c4_delegation_chain/compliant_chain_of_three.py"
    ]
  },
  "conventions": {
    "Line length": "at most 79 characters (PEP 8)",
    "Imports": "absolute only; a relative import is forbidden"
  }
}
```

A file that leaves a member out says less than it seems to say: a reader
cannot tell an empty `checked_rules` from a missing one. That is why
`reject_a_missing_language_field` — the schema check that requires every
member of a language file — refuses one, and the member list it reads is the
only place the set is written down. The schema lists optional members in
`OPTIONAL_LANGUAGE_FILE_KEYS`.

## One rule, end to end

The two layers above meet in one function, `derived_rules_of`. It takes the
general layer and one language file, and returns one record per rule that
language is governed by. This section builds both layers from scratch and
watches one rule come out the other end.

The section that follows this one explains each member on its own. This one
shows how they fit together, so that the later explanations have somewhere to
attach.

### Step 1: the general layer states the rule

The general layer states the rule and names the quantity. It states no
number, and it names no language:

```python
from spec.rule_registry import ActiveSmell, SmellId, general_layer_of

general = general_layer_of({
    "smells": {
        "SMELL-H1": {
            "status": "active",
            "name": "Excessive Arguments",
            "severity": "HIGH",
            "rule": "A function takes more than {parameter_limit} parameters.",
            "fix": "Split the function by responsibility.",
            "measure": "parameters_in_signature",
            "parameters": {"parameter_limit": "positive_integer"},
            "fix_ref": ["T14"],
        },
    },
    "transformations": {
        "T14": {
            "name": "Function Decomposition by Responsibility",
            "trigger": "A function takes more parameters than its limit",
        },
    },
})

entry = general.smells[SmellId("SMELL-H1")]
assert isinstance(entry, ActiveSmell)
assert entry.rule == "A function takes more than {parameter_limit} parameters."
assert entry.quantity is not None
assert entry.quantity.measure == "parameters_in_signature"
assert entry.fix_ref == ("T14",)
```

The sentence carries `{parameter_limit}` where a reader expects a number. That
hole is deliberate, and the next step fills it.

### Step 2: a language file supplies the number

The language file adopts the rule, gives the parameter a value, and names the
files a test runs the checker over:

<!-- pytest-codeblocks:cont -->

```python
from spec.rule_registry import ParameterName, language_file_of

first_language = language_file_of({
    "paths": ["**/*.py"],
    "required_rules": ["SMELL-H1"],
    "checked_rules": ["SMELL-H1"],
    "parameters": {"SMELL-H1": {"parameter_limit": 5}},
    "examples": {
        "SMELL-H1": [
            "examples/quality-analysis/smell_h1_excessive_parameters/violation_six_positional.py",
            "examples/quality-analysis/smell_h1_excessive_parameters/compliant_six_positional.py",
        ],
    },
    "conventions": {"Line length": "at most 79 characters (PEP 8)"},
}, general)

h1_parameters = first_language.parameters[SmellId("SMELL-H1")]
assert h1_parameters[ParameterName("parameter_limit")] == 5
```

`language_file_of` takes `general` as its second argument. That is the one-way
reference in the signature: the language file reads the general layer, and the
general layer never reads a language file.

### Step 3: the two layers meet

`derived_rules_of` puts the language's value into the general layer's
sentence, and says who reports a violation:

<!-- pytest-codeblocks:cont -->

```python
from spec.rule_registry import derived_rules_of

first_rule, = derived_rules_of(general, first_language)

assert first_rule.smell_id == "SMELL-H1"
assert first_rule.severity == "HIGH"
assert first_rule.sentence == "A function takes more than 5 parameters."
assert first_rule.enforcement == "checker"
assert first_rule.fix_ref == ("T14",)
```

Four separate claims of this page are visible in that one record:

| The record says | The page's claim |
|---|---|
| `sentence` holds `5`, and `entry.rule` holds `{parameter_limit}` | The general layer states no number; the language supplies it |
| `severity` is `HIGH`, and no file member holds it | The letter in the ID is the severity |
| `enforcement` is `checker` | `SMELL-H1` is in this language's `checked_rules` |
| `fix_ref` is still `("T14",)` | The fix belongs to the rule, not to the language |

### Step 4: a second language, a different number

The same general layer serves a second language. This one sets a smaller
limit, and has no checker of its own:

<!-- pytest-codeblocks:cont -->

```python
second_language = language_file_of({
    "paths": ["**/*.second"],
    "required_rules": ["SMELL-H1"],
    "checked_rules": [],
    "parameters": {"SMELL-H1": {"parameter_limit": 4}},
    "examples": {},
    "conventions": {},
}, general)

second_rule, = derived_rules_of(general, second_language)

assert second_rule.smell_id == first_rule.smell_id
assert second_rule.sentence == "A function takes more than 4 parameters."
assert second_rule.enforcement == "reviewer"
```

The glob `**/*.second` stands for some other language, so that this example
asserts nothing about the languages in `rules/`.

Two facts sit side by side in that comparison. The two languages share one
`smell_id`, so this is one rule. The two sentences differ, so the number is
the language's. A reader of either generated document sees a whole sentence,
and neither document has to know that the other exists.

## What each member means

### `name` — the words a heading shows after the ID

A smell's page is headed by its ID and its name, such as
`SMELL-H1: Excessive Arguments`, and the index of every smell shows the name in
a table cell. A link reaches the page by its ID alone, so renaming a smell
moves no link.

A name obeys three rules:

- It holds at least one character.
- It holds only letters, digits, spaces and the marks `(`, `)`, `-` and `/`.
  Each of these renders as itself in a heading. Any other mark can render as
  other text: a link shows only its label, an HTML tag disappears, and a
  closing `#` is dropped. The heading then shows other words than the
  registry holds.
- With `(`, `)` and `/` removed, it is a sequence of words of letters and
  digits, with exactly one space or one `-` between each pair.
  - GitHub and Zensical both drop `(`, `)` and `/` from an anchor. GitHub turns
    each space into `-`, and Zensical turns a run of spaces and `-` into one
    `-`. A name such as `What / How` therefore gets `what--how` on GitHub and
    `what-how` on Zensical, and a link reaches only one of them.

Both rules exist so that every accepted name gets one anchor on both sites and
renders as itself. `tests/rule_documents/test_smell_name_anchor.py` states
these two results as properties and checks them on generated names.

The language check that reads `rule` and `fix` reads `name` too. Every
language's document links the smell's page, whose heading shows the name, so
a name such as `Missing Type Annotations (TypeScript Only)` is false for every
other language. The language files already state which languages adopt a rule.

```python
import pytest

from spec.rule_registry import RegistryRejection, smell_name_of

assert smell_name_of("Excessive Arguments") == "Excessive Arguments"

with pytest.raises(RegistryRejection):
    smell_name_of("Deep [Call](target) Chain")
```

A retired entry has no name, because it states no rule a reader looks up by
name.

### `rule` — the sentence every rendering quotes

Every rendering quotes this sentence, so no two renderings can state a
different scope for one rule.

A code span is permitted, because every rendering shows an identifier the same
way. **An emphasis marker outside a code span is forbidden.** The renderings
disagree about emphasis by design: a checklist cell makes bold the word a
reader scans a table for, while the taxonomy puts the same word in italics
inside its prose. A sentence that carried one marker would force the other
rendering to show the wrong one. So the sentence carries neither marker, and
each rendering adds its own while generating.

Inside a code span those characters are plain text rather than markup, so every
check reads the sentence with the code spans removed. A sentence that names
`FIX_REFERENCES` or `__init__` is therefore valid.

**Text in braces inside a code span is forbidden, and so is a pair of braces
that opens in one code span and closes in another.** The checks read
placeholders from the prose only, while a rendering replaces a placeholder
wherever it stands, code spans included. The two agree only when they find the
same placeholders. A code span that quotes `f"{name}"` would therefore change
in at least one rendering. A single brace inside a code span, such as `{`, is
permitted, because no rendering replaces it.

These four sentences are accepted, and the last two show the code-span rule at
work:

```python
from spec.rule_registry import ParameterName, rule_sentence_of

plain = rule_sentence_of("A function has no docstring.", [])
with_placeholder = rule_sentence_of(
    "A function takes more than {parameter_limit} parameters.",
    [ParameterName("parameter_limit")],
)
names_a_dunder = rule_sentence_of("A class defines `__init__` twice.", [])
holds_a_digit = rule_sentence_of("A call passes `sys.argv[1]` unchecked.", [])

assert plain.endswith("docstring.")
assert "{parameter_limit}" in with_placeholder
assert "__init__" in names_a_dunder
assert "argv[1]" in holds_a_digit
```

A sentence states no number either. A language file cannot override a number
written into the sentence, so one ID would state two limits — the sentence's
and the language's — with nothing deciding which one holds. A **placeholder**
is how the sentence reads a number it does not state, and putting one
language's values into the placeholders produces the whole sentence:

```python
from spec.rule_registry import ParameterName, RuleSentence, sentence_with_values

sentence = RuleSentence("A function takes more than {parameter_limit} parameters.")
rendered = sentence_with_values(sentence, {ParameterName("parameter_limit"): 5})
assert rendered == "A function takes more than 5 parameters."
```

Six sentences are rejected, one for each way a sentence can fail. The entry
under test declares one parameter, `depth_limit`:

```python
import pytest

from spec.rule_registry import ParameterName, RegistryRejection, rule_sentence_of

declared = [ParameterName("depth_limit")]
rejected = [
    "A **class** hierarchy nests too deeply.",        # emphasis outside a span
    "A class hierarchy nests deeper than 2 levels.",  # a number of its own
    "A class hierarchy nests deeper than {depth levels.",   # a stray brace
    "A class hierarchy nests deeper than {levels} levels.",  # unknown parameter
    "A class nests deeper than {depth_limit} in `{x}`.",  # braces in a span
    "",                                               # no sentence at all
]

for sentence in rejected:
    with pytest.raises(RegistryRejection):
        rule_sentence_of(sentence, declared)
```

Each rejection carries a sentence of its own, written in the schema module.
This page does not copy those sentences, because the module is where they
belong.

### `fix` — the sentence that says how to remove a violation

Every rendering of a rule shows its fix beside it, so the fix is stated once,
here, for the same reason the rule is. `fix_ref` names the rewrites in the
catalog. `fix` tells a reader what to do without opening the catalog, and a
rule with no transformation still has one.

The fix obeys the rule sentence's checks on prose: no emphasis marker, no
stray brace, no text in braces inside a code span, no number of its own, and no
placeholder that names no declared parameter. It differs from the rule sentence in two ways:

- **A declared parameter may go unread.** "Split the function by phase" holds
  whatever the limit is, while "flatten to at most {depth_limit} levels"
  needs the number.
- **A link is forbidden.** The renderings sit in different directories, so a
  relative link that resolves from one points at no file from another. Each
  rendering links the transformations `fix_ref` names, with a path it computes
  for its own directory, so every link beside a fix is one `fix_ref` names.
  - The generator `uv run python -m rule_documents` enforces this rule, not
    this schema. It renders each fix with `cmarkgfm`, the Markdown library
    GitHub uses, and rejects a fix whose rendering holds a link.
  - A renderer knows every link form, including a bare `www.` address or
    email address. A list of patterns misses some of them.

```python
from spec.rule_registry import ParameterName, fix_sentence_of

declared = [ParameterName("depth_limit")]

assert fix_sentence_of("Prefer composition over inheritance.", declared)
assert "{depth_limit}" in fix_sentence_of(
    "Flatten the hierarchy to at most {depth_limit} levels.", declared
)

```

### `measure` and `parameters` — the quantity, and what it is compared against

**The measure belongs to the rule, not to the checker that enforces it.** A
limit means nothing without its unit. The limit in `SMELL-H1` is a claim about
a reader: how many parameters someone can hold in mind while using the function
correctly, in the sense [Cognitive Load](../principles/cognitive_load.md)
gives the term. The number says nothing until a reader knows what is counted.

That claim is the rule, and it does not vary by language, so the general layer
states the measure. What varies is the price of one unit to a reader of that
language, so a language file states the value alone.

A language that kept the ID and changed the quantity would leave one ID naming
two claims. The generated checklist shows one sentence per rule for every
language, so one language would carry a sentence that is false about what its
checker measures.

Which quantities exist is the registry's content, so this page lists none: a
list here would be a second place to change when someone adds a quantity. A
rule whose verdict rests on a judgement rather than a count carries no measure,
and its `quantity` member is `None`:

```python
from spec.rule_registry import ActiveSmell, smell_entry_of

qualitative = smell_entry_of("SMELL-C4", {
    "status": "active",
    "name": "Deep Call Chain",
    "severity": "CRITICAL",
    "rule": "A call chain reaches actual work through calls that add no value.",
    "fix": "Flatten the chain into one orchestrator that calls the utility functions directly.",
    "fix_ref": ["T4"],
})

assert isinstance(qualitative, ActiveSmell)
assert qualitative.quantity is None
```

Such a rule needs no number, so no language file states one for it.

`ParameterType` in the schema module is the parameter type vocabulary. It is
small because every parameter of a measure is a count that a measured quantity
is compared against. Widening that vocabulary must be a deliberate edit to the
schema module. A registry file cannot introduce a new type.

**A parameter name belongs to exactly one active smell.** A reader of the
generated checklist sees a name such as `statement_limit` with no smell beside
it, and a checker looks a threshold up by its name alone. A name two rules
share therefore names neither of them: the reader cannot tell which number
applies, and a checker hands one rule's detector the other rule's threshold. So
the general layer is rejected when two active smells declare one parameter
name. A retired smell declares no parameter, so it never takes part.

### `fix_ref` — the rewrites that fix a violation

Each entry is an ID such as `"T3"`. It must not be a URL, and it must not be a
document anchor: the generator builds the link to the transformation's page
from its ID, so the link cannot drift from the page it points at.

`fix_ref` is a sequence, because the right rewrite can depend on why the rule
fired, and a rule that states one fix for two defects sends half its readers to
the wrong rewrite. `SMELL-H6` fires in two cases. In the first, a function
receives a grouping of unrelated parameters, and the fix is to dissolve the
grouping. In the second, a function receives a whole object and reads two
fields of it, and the fix is to pass those two fields.

**Order carries meaning: the first entry is the fix a reader reaches for
first**, and a rendering with room for one fix names that one. Reordering the
sequence therefore changes what the guideline recommends. The order survives
loading, and an anchor in place of an ID does not:

```python
import pytest

from spec.rule_registry import RegistryRejection, fix_reference_of

assert fix_reference_of({"fix_ref": ["T6", "T13"]}) == ("T6", "T13")
assert fix_reference_of({"fix_ref": ["T13", "T6"]}) == ("T13", "T6")
assert fix_reference_of({}) == ()

with pytest.raises(RegistryRejection):
    fix_reference_of({"fix_ref": ["transformation-catalog.md#t6-parameter-object"]})
```

The first two lines return different values, which is the whole point: the two
sequences hold the same IDs and recommend different things.

A single-element sequence is the ordinary case, and the shape does not vary
with the count. If one fact had two spellings, every consumer would have to
convert one spelling into the other before using it, and a diff between two
entries could show a difference that is not there.

### A retired entry

A retired entry keeps the ID's meaning after the rule stops being enforced. It
does two jobs: it stops anything from reusing the number, and it gives the
retired smell's page a source.

On disk it is short, because it states no rule:

```json
{
  "SMELL-C2": {
    "status": "retired",
    "retired_in": "1.4.0",
    "absorbed_by": "SMELL-C3"
  }
}
```

A retired entry states no rule, so it has no severity to prioritise and no
sentence a generator could build a checklist row from. `absorbed_by` names the
rule that took over. It is optional, because an ID can retire with nothing
replacing it.

The record that reaches a consumer has no place to put a rule or a severity:

```python
from spec.rule_registry import RetiredSmell, smell_entry_of

retired = smell_entry_of("SMELL-C2", {
    "status": "retired",
    "retired_in": "1.4.0",
    "absorbed_by": "SMELL-C3",
})

assert isinstance(retired, RetiredSmell)
assert retired.retired_in == "1.4.0"
assert retired.absorbed_by == "SMELL-C3"
assert "name" not in RetiredSmell._fields
assert "rule" not in RetiredSmell._fields
assert "severity" not in RetiredSmell._fields
```

A consumer that matches on `ActiveSmell | RetiredSmell` therefore cannot ask a
retired entry for a sentence. The question does not type-check.

### `required_rules` and `checked_rules` — two different questions

`required_rules` is the rule set for this language: what a reader of the
guideline must satisfy, whether or not a tool looks. A language that adopts
nothing is governed by nothing, so `required_rules` is never empty.

`checked_rules` declares which adopted rules have detectors. A test compares
the shipped declaration against the set of IDs the package can emit.
The build fails if a detector emits an undeclared ID.

`checked_rules` may be empty. A language the guideline governs without a
checker of its own adopts its rules and reports none. A rule that is in
`required_rules` and not in `checked_rules` is one a reviewer enforces.

That difference is the whole of `enforcement_of`:

```python
from spec.rule_registry import SmellId, enforcement_of

checked = frozenset({SmellId("SMELL-H1")})

assert enforcement_of(SmellId("SMELL-H1"), checked) == "checker"
assert enforcement_of(SmellId("SMELL-H5"), checked) == "reviewer"
```

A reader of a generated document sees the result of that call, so the document
says who reports each rule rather than leaving the reader to guess.

A consumer receives both as sets, because their order carries nothing. A
repeated ID in the file is rejected before the set is built, so nothing
downstream has to decide what the repeat meant.

### `parameters` — a value for every measured rule the language adopts

The keys are exactly the rules this language adopts that declare a measure.
A reported rule and a rule a reviewer applies are alike here, because a
reviewer who applies a rule by reading the code still needs its number written
down. `SMELL-H5` limits inheritance depth, no checker computes that depth, and
the number is what the reviewer needs.

Step 4 above is that case: `second_language` reports nothing, states
`parameter_limit` anyway, and its sentence comes out whole. The sentence reads
the value through a placeholder, so a file that left the value out would hand
the reviewer a sentence that states no limit at all:

```text
A function takes more than {parameter_limit} parameters.
```

Such a file is rejected, so no rendering ever receives that sentence.

A number for a rule the language does not adopt is rejected too. That value
would govern nothing.

### `examples` — the files a verdict is asserted against

For a reported rule, the examples are the files a test runs the checker over in
order to assert the verdict. One kind of file alone does not assert it: a
checker that reports the smell on every input passes a violation file, and a
checker that reports nothing passes a compliant file.

So a reported rule names at least one file whose name begins `violation_`, and
at least one whose name begins `compliant_`. The pair in step 2 above is the
shape:

```text
examples/quality-analysis/smell_h1_excessive_parameters/violation_six_positional.py
examples/quality-analysis/smell_h1_excessive_parameters/compliant_six_positional.py
```

An adopted rule with no checker has no verdict to assert, so its entry names
whichever files a reader learns the rule from.

Every path names a file that exists and matches one of `paths`, so an example
cannot be a file of another language. Matching is glob matching over the path.
A brace alternation — a pattern listing several endings inside braces — is not
expanded, so a language whose `paths` spells one matches no example.

Every path is also relative to the repository root, and takes no `..` step out
of it. The glob does not settle that on its own: `**/*.py` matches
`/etc/x.py` as readily as `examples/x.py`, and joining an absolute path to the
root discards the root — so without the rule, an example could name a file the
repository does not hold.

The rule is read in the stricter of the two path flavours, so one candidate
gets one verdict on every host. A Windows reader splits `..\outside\x.py` into
parts and sees the `..`, and treats `C:/x.py` as anchored; a POSIX reader sees
one long filename in each and accepts it. The join that follows uses whichever
flavour the host runs, so reading the rule the permissive way would let both
out of the repository on Windows and nowhere else.

### `conventions` — the rules that carry no ID

`conventions` holds the language's rules that carry no smell ID, such as line
length and import form. A statement here names no smell ID: a rule with an ID
belongs to the general layer, and stating it here as well makes one rule two. A
number is permitted, because a convention is language-specific and has no
general layer to hold its unit.

The two entries in the derived-layer example above show the shape: a short
name, and a statement a reader can act on.

### `guideline_version` — the release a file is written for

`guideline_version` names the guideline release a language file is written
for, such as `"10.1.0"`. A rule ID can mean something else in another release,
so the version tells a checker whether it reads the file the way its author
meant. The value is a non-empty string, and the schema checks no format: the
checker compares it with its own version by exact match, so a misspelled
version fails that comparison.

The schema only reads the member. The comparison is made where a team's file is
loaded, and a mismatch stops the run with exit status 2; the
[tool manual](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/src/python_quality_analysis/README.md)
states it. The shipped `rules/python.json` and `rules/typescript.json` state the
version of the release they ship in.

### `levels` — what a violation of a checked rule does to a run

`levels` controls how the checker handles a violation of a checked rule.
A language file may assign levels only to rules it lists in `checked_rules`.
Reporting violations without failing the run gives consumers time to fix
them before the rule starts failing CI.

See the
[checker manual](https://github.com/CyberAgentAILab/CodeMeijin/blob/main/src/python_quality_analysis/README.md)
for the accepted levels, their effects, and the default when a level is omitted.

## What a declaration does not reach

No candidate file decides the next four rules, so they are stated here for an
author and a reviewer:

- **Whether a checker computes the quantity its language declares.** That is a
  fact about the checker's code. Take a measure defined as the statements in a
  function body, and a checker that counts physical lines instead. Wrapping one
  call across four lines adds no fact a reader must hold, and it triples the
  count, so that checker measures layout rather than load. It enforces a
  different rule, so that ID does not appear among the rules it reports. The
  test that pairs the declaration against the IDs the package emits is what
  makes a mismatch visible.
- **An ID is never reused.** A retired number stays retired, the numbers around
  it keep their own, and nothing shifts up to fill the gap. A number identifies
  one rule for the life of the guideline, so a report, a commit message or a
  code comment naming an ID means the same thing years later. A registry that
  reuses a retired number looks valid and is wrong about history.
- **A proposed rule that nobody has implemented has no entry.** The registry
  states what the guideline asserts, and a proposed rule asserts nothing. This
  costs something worth stating plainly: the registry cannot tell a contributor
  that an open proposal already claims a number, so choosing the next ID means
  reading the issue tracker as well as the registry. What it buys is the closed
  set of states above — a third status would put a state into every consumer
  that no entry exercises.
- **A rule sentence is one sentence.** Prose that contains abbreviations makes
  a sentence boundary hard to decide reliably. Everything else about the
  sentence is checked.

## The laws that hold for every language

Three checks read more than one file, so they are separate functions rather
than part of either constructor:

- **At least one language adopts every active smell.** The general layer holds
  no rule that no language governs. The reference runs one way, so
  `quality_rules.json` alone cannot show that a rule is unadopted — nothing in
  that file says which languages exist. Without this check, a rule could be
  stated, rendered into the shared checklist, and enforced nowhere.
- **No rule sentence names a language**, as described above.
- **Every example path names a file that exists.** This is the one check that
  reads the filesystem, so it stands apart for two reasons: a loader stays
  pure, and a checker installed from a package has no `examples/` directory to
  look in.

The first of those needs both layers in hand. Here a general layer states two
rules, one language adopts one of them, and the law finds the other:

```python
import pytest

from spec.rule_registry import (
    RegistryRejection,
    general_layer_of,
    language_file_of,
    reject_an_unadopted_smell,
)

two_rules = general_layer_of({
    "smells": {
        "SMELL-C4": {
            "status": "active",
            "name": "Deep Call Chain",
            "severity": "CRITICAL",
            "rule": "A call chain reaches actual work through calls that add no value.",
            "fix": "Flatten the chain into one orchestrator that calls the utility functions directly.",
            "fix_ref": ["T4"],
        },
        "SMELL-M6": {
            "status": "active",
            "name": "What/How Comment",
            "severity": "MEDIUM",
            "rule": "An inline comment states what the code does.",
            "fix": "Rewrite the comment to state why.",
            "fix_ref": ["T4"],
        },
    },
    "transformations": {
        "T4": {"name": "Call Chain Flattening",
               "trigger": "A call chain delegates without adding value"},
    },
})

adopts_one = language_file_of({
    "paths": ["**/*.py"],
    "required_rules": ["SMELL-C4"],
    "checked_rules": [],
    "parameters": {},
    "examples": {},
    "conventions": {},
}, two_rules)

with pytest.raises(RegistryRejection):
    reject_an_unadopted_smell(two_rules, [adopts_one])
```

`general_layer_of` accepts `two_rules` on its own, because nothing in that
document says which languages exist. Only the check that reads both layers can
see that `SMELL-M6` governs nothing.

The derivation carries its laws as contracts, so each law is checked on every
input that reaches the function it is stated on, rather than on the two files
in `rules/`. Each law is stated twice: once on the function that establishes
the value it speaks about, and once on `derived_rules_of`, where the same law
speaks about the finished records.

| Law | Established on | Composed on |
|---|---|---|
| One record per adopted rule | `adopted_ids_in_order` | `derived_rules_of` |
| Rules marked as checker-enforced match `checked_rules` | `enforcement_of` | `derived_rules_of` |
| No placeholder left for a parameter the language gives a value | `sentence_with_values` | `derived_rules_of` |
| Every threshold positive | `parameter_value_of` | `derived_rules_of` |

The two statements of one law are not the same statement. On the left the law
is about one value the function returns; on `derived_rules_of` it is about the
whole record set, and it holds there only if the composition kept it. The next
section says why only the left column can be searched.

`derived_rules_of` also states three preconditions: the general layer states
every rule the language adopts, `checked_rules` is a subset of
`required_rules`, and every threshold that arrives is positive. A record built
directly, rather than through the loader, carries no guarantee that the
loader's checks ran, because a type does not say that a value was built by its
constructor.

### What a solver checks here

[Specification SSoT](../principles/specification_ssot.md) ranks a searched
contract above a sampled property, and CrossHair is the instrument it names. It
searches the established form of all four laws:

```sh
uv run crosshair check spec.rule_registry.adopted_ids_in_order
uv run crosshair check spec.rule_registry.enforcement_of
uv run crosshair check spec.rule_registry.sentence_with_values
uv run crosshair check spec.rule_registry.parameter_value_of
```

That search depends on two decisions about how the schema is spelled, and on
one rule about where a law goes.

#### An identifier is a subclass of `str`, not a `NewType`

`NewType` builds a function at runtime, and CrossHair's type unification needs
a class where a function stands, so an identifier written that way inside a
generic — `frozenset[SmellId]`, `Mapping[ParameterName, int]` — aborts the
search before it starts. A subclass reads the same way to a type checker,
which treats both forms as distinct from `str`, and lets the search run. What
it costs is content, not the search:

| How an identifier is spelled | Does the search run? | Is the string content symbolic? |
|---|---|---|
| `NewType("SmellId", str)` | No — unification rejects a function inside a generic | — |
| `class SmellId(str)` | Yes | No — the value CrossHair builds is always `""` |
| plain `str` | Yes | Yes, including whether one string contains another |

So a law about a *set* of identifiers is searchable over the subclasses: the
solver chooses which IDs are in which set, and the laws about one record per
adopted rule and about the reported set are exactly that kind of law. A law
about the *characters* of an identifier is not: every instance the search
builds is the empty string, so the law holds and nothing has been tested.

#### A law goes where its value is established

Searching `derived_rules_of` alone reports nothing about any of the four laws,
and the reason is the empty identifier above. Building one record reads the
severity letter out of the rule's ID, no ID a search builds carries a letter,
and reading a letter that is not there is a rejection — so every path that
would build a record ends in that rejection instead. What is left to search
are the paths that build no record, and a law about records says nothing
there. The record set is also where the laws about a sentence and a number are
out of reach for a second reason: reaching them needs
`language.parameters[smell_id]` non-empty for an adopted ID, which needs two
collection keys to agree, and CrossHair makes its branch choices
probabilistically, biased toward empty collections.

A measurement, not only reasoning, shows that the rejection closes the search.
Given a single postcondition saying the record set is empty, a search of
`derived_rules_of` reports no counterexample — it can build no state that
holds a record. Replace the rejection in `severity_of` with a default
severity, and the same search answers at once with a one-record set. The
default is the worse function, because a malformed ID would then carry a
severity nobody declared, and stating each law where its value is established
buys the search back without it.

Stated on the function that establishes the value, each law is searched,
because there the value is an argument and there is nothing to read out of an
identifier:

- `adopted_ids_in_order` takes the adopted set and returns the IDs in order.
  One record per adopted rule becomes one ID per adopted rule, which is set
  algebra over identifiers — the part the subclasses keep.
- `enforcement_of` takes one ID and the reported set. The law about the
  reported set becomes a law about one rule's reporter.
- `sentence_with_values` takes the sentence as a plain `str`. A counterexample
  is a sentence that still holds a placeholder, and only plain `str` gives the
  solver characters to place one in.
- `parameter_value_of` takes the value as `object`. It either returns a
  positive integer or rejects. On `derived_rules_of` the same law only
  *propagates*: it holds of numbers that arrive positive.

So the left column of the table above is what a solver checks, and the
statements on `derived_rules_of` are what the property tests check. That split
is the rule this schema follows elsewhere for a different reason.
[Function design](../principles/function_design.md) asks that a utility be
independently testable. Independently searchable turns out to mean the same
thing.

#### A parameter type is an enum, not a `Literal`

CrossHair cannot build a value of a `Literal`: constructing a proxy for one
raises `TypeError`. `ParameterType` and `RuleLevel` sit inside a record the
searched laws take as an argument, so each is a `StrEnum` instead. The declared strings are
unchanged, and a type checker reads a `StrEnum` member as strictly as a
`Literal`.

#### Each law breaks under the search

A search that reports nothing proves nothing until the law is broken. For each
law, a copy of this module with that law's implementation defeated makes the
search report a counterexample:

| The law's implementation, defeated | What the search reported |
|---|---|
| `adopted_ids_in_order` dropping the first ID | `adopted_ids_in_order(frozenset({SmellId()}))`, which returned `()` |
| `enforcement_of` inverted | `enforcement_of(SmellId(), frozenset())`, which returned `'checker'` |
| The substitution looking for `[name]` instead of `{name}` | `sentence_with_values('{}', {ParameterName(): 100})` |
| `parameter_value_of` accepting `value < 0` instead of `value < 1` | `parameter_value_of(ParameterName(), 0)` |

Inject the same four defects into a copy where each law is stated only on
`derived_rules_of`, and the search reports the one that empties the record set
and nothing about the other three. That is what the paragraph above predicts,
and it is the reason this module states each law twice.

Five other ways of stating these laws make the search vacuous. Three are
preconditions that constrain an identifier's characters — a validating
`__new__`, a regular-expression `fullmatch`, and a test of the ID's length and
severity letter — and each one is vacuous because the identifier the search
builds is empty. The fourth keeps law 2 on `sentence_with_values` with the
sentence still typed `RuleSentence`, which is vacuous for the same reason.

The fifth gives no sign that it is vacuous. The module writes its contracts
with `deal`, a contract library, and this form reads the argument inside the
contract as `_.values`:

<!-- not executed: a decorator line with no function under it -->
<!-- pytest.mark.skip -->
```python
@deal.ensure(lambda _: all(f"{{{name}}}" not in _.result for name in _.values))
```

`deal` passes the arguments as an object that subclasses `dict`, so
`_.values` is `dict.values`, the method, and not the argument named `values`.
The contract raises the same `TypeError` in the clean module and in the bugged
one, so it tests nothing while the search still prints output. Reading it by
subscript, `_["values"]`, is what the module does. A vacuous check that looks
like a run is worse than no check, and only breaking the law on purpose tells
the two apart.

#### Two statements a search requires

A search reaches inputs that no loader passes on, so two functions state what
a loader would otherwise guarantee.

`derived_rules_of` indexes the general layer by every adopted ID. Its first
precondition states that the layer holds them. Without it, an ID the general
layer does not state reaches a bare `KeyError`, although the loader rejects
that case.

`severity_of` reads the severity letter by position. An ID shorter than that
position holds no letter to read, and `severity_of` rejects it instead of
raising `IndexError: string index out of range`. Reading a letter that is not
there is a rejection, not an indexing accident, and that holds for any caller.

#### What stays sampled

The property tests beside the validation cases stay, and they test something
the solver does not. They build a JSON document from a generated candidate
and run the whole loader, `language_file_of`, on it, with real IDs and real
sentences, while the solver hands one utility at a time values it built
itself. They are also what checks the four laws in their composed form, on
`derived_rules_of`, which is the form no search reaches. One of them is a
metamorphic
law — adopting one more rule leaves every other record alone — which is not
one of the four contracts, so nothing searches it.

No CI job runs the searches above: a search has no fixed running time, and
each of these takes minutes.

## The validation cases

The schema decides a finite set of condition combinations: a status, the
presence or absence of a handful of members, and an ID set that either names a
rule or does not. Those combinations are stated as decision tables in files
rather than left to the types alone.

Each candidate is a nested document with optional members, so the tables are
JSON, the format
[Specification SSoT](../principles/specification_ssot.md#format-selection-human-readable-and-battle-tested-parser)
approves for that shape. The standard library's `json` module parses them. A
case spells its candidate exactly as a registry file does, and the schema
module's tests consume the same cases rather than a second copy written by
hand.

Each table is an object whose `cases` array holds one case per candidate. A
case has these members:

| Member | Meaning |
|---|---|
| `case` | A short name for the case, so this page and a test failure can name it |
| `smell_id`, `entry` | Smell table only: the key of the smell entry under test, and the entry |
| `document` | Language table only: the whole language file under test |
| `verdict` | `accepted` or `rejected` |
| `decided_by` | The symbol in `spec/rule_registry.py` that decides this case |
| `rejection` | What the error must tell the reader; present only on a rejected case |

`spec/validation_case_reader.py` reads the cases. It rejects a case that holds
any other member, or that lacks a member its verdict needs, so a misspelt key
stops the run instead of removing a case from it.

Two cases of `spec/registry_validation_cases/smell_entry_cases.json` show the
table at work. The first is accepted:

```json
{
  "case": "active_parameterized",
  "smell_id": "SMELL-H1",
  "entry": {
    "status": "active",
    "name": "Excessive Arguments",
    "severity": "HIGH",
    "rule": "A function takes more than {parameter_limit} parameters.",
    "fix": "Split the function by responsibility.",
    "measure": "parameters_in_signature",
    "parameters": {"parameter_limit": "positive_integer"},
    "fix_ref": ["T14"]
  },
  "verdict": "accepted",
  "decided_by": "measured_quantity_of"
}
```

The second is rejected. This example reads it from the table rather than
copying it, because its `rejection` holds a sentence the schema module raises:

```python
import json
from pathlib import Path

import pytest

from spec.rule_registry import RegistryRejection, smell_id_of

table = json.loads(
    Path("spec/registry_validation_cases/smell_entry_cases.json").read_text()
)
case = next(case for case in table["cases"] if case["case"] == "smell_id_malformed")

assert case["smell_id"] == "SMELL-X1"
assert case["verdict"] == "rejected"
assert case["decided_by"] == "smell_id_of"

with pytest.raises(RegistryRejection) as rejection:
    smell_id_of(case["smell_id"])
assert str(rejection.value) == case["rejection"]
```

The rejected case differs from a valid entry in one place, `smell_id`. Its
`decided_by` names the one symbol that notices, and its `rejection` states what
the reader must be told.

A test asserts that every `decided_by` names a symbol the module defines, so a
rename cannot leave a case citing something that is gone.

Each case is written against a candidate that is valid apart from the defect
under test. A rejected case therefore isolates one defect, and a failure names
a single cause. Two limits come with that.

First, the tables do not enumerate combinations of two independent defects, and
a loader may report either one first. Second, one defect sometimes entails
another: an ID a language does not adopt cannot carry a legal example either.
In that case the case cites the symbol that decides the **cause**, not every
check the candidate also fails.

### The registry each case is read against

Half the schema is cross-references, so a case is only decidable inside a
registry. Both tables are read against
`spec/registry_validation_cases/smell_entry_neighbours.json`,
which holds the transformations `T3`, `T4` and `T14`, and five smells:

| ID | Status | Severity | Measure and parameter | `fix_ref` |
|---|---|---|---|---|
| `SMELL-H1` | active | HIGH | `parameters_in_signature`, `parameter_limit` of type `positive_integer` | `T14` |
| `SMELL-H2` | active | HIGH | `enclosing_conjuncts`, `nesting_limit` of type `positive_integer` | `T3` |
| `SMELL-C4` | active | CRITICAL | none | `T4` |
| `SMELL-M6` | active | MEDIUM | none | none |
| `SMELL-C2` | retired | — | — | — |

Each of the five lets a case pose something no other one can:

- `SMELL-H1` and `SMELL-H2` both take parameters, so a case can pose a wrong
  parameter and a second measure.
- `SMELL-C4` is reported by a checker and takes no parameter.
- `SMELL-M6` has no `fix_ref`, so a case can pose a reported rule with no fix.
- `SMELL-C2` is retired, so a case can pose a language adopting a retired rule.

This registry is a file rather than test code for two reasons. This page states
it, so it is part of the tables' own specification. And both the case-driven
tests and the property tests read it, so a law and a case speak about one rule
set.

A case of the smell table is the entry under test, read against the other four
smells. A case of the language table is the whole file under test, and its
`paths` member is what decides whether an example path belongs to it.

Because an example path names a real file, every example path is a path in
this repository — except in the cases that pose a path leading out of it.

### What no case decides

A rule has no case where no single candidate can pose it:

- **The file set**, and the general layer's top-level object, are about the
  directory and the document rather than about an entry.
- **A transformation entry** has a different set of members again, so no
  case of either table holds one. Its four checks — both members present,
  and neither of them empty — sit in
  `tests/documentation_architecture/test_rule_registry_untabulated_defects.py`.
- **Whether a checker computes its declared quantity**, and the two rules about
  the numbering over time, are the authoring rules above. No single file state
  violates them.
- **Every active smell being adopted somewhere** is a fact about every language
  file at once, so no one candidate entry or candidate file decides it. A smell
  entry cannot show that something adopts it, and a language file cannot show
  that a rule it omits is adopted elsewhere. The example in the laws section
  above needs both layers for exactly this reason.

## What this schema does not cover

- **The registry's contents.** Which rules exist, what each sentence says, and
  which measures exist is the registry files' business, not this page's.
- **The loader.** How the files are read is settled where the loader is
  written. The schema module fixes what must be rejected and the sentence that
  reports it; a loader prefixes the source, so a reader sees
  `rules/python.json: paths is missing`.
- **The generator.** Which documents are rendered from the registry is a
  separate decision.
