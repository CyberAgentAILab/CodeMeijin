"""Normative specifications for the quality smells the checker detects.

Each module here is the single source of truth for one smell's verdict:
a slow, obviously-correct reference model that fixes the answer for an
arbitrary input. The detectors in ``src/python_quality_analysis`` are
the fast implementations, and a differential test compares each against
the model it implements.

This is the form ``docs/principles/specification_ssot.md`` prescribes
for a rule whose correctness is obvious in a naive version but not in
the real one — a reference model in code, parsed by the language
runtime, checked by differential comparison, with no bespoke parser
anywhere in the trust chain.
"""
