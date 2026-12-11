"""Apply the level of each checked rule to the violations a run found.

A language file gives each checked rule a level. An ``off`` rule is
not reported, and only an ``error`` violation fails the run, so a new
or stricter rule can ship as ``warn`` and let a project fix its
violations before its CI fails on them.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from python_quality_analysis.language_derivation import (
    DEFAULT_RULE_LEVEL,
    RuleLevel,
)
from python_quality_analysis.report_records import (
    LeveledViolationRecord,
    ViolationRecord,
)
from python_quality_analysis.rule_registry import SmellId


def level_of_record(
    record: ViolationRecord, levels: Mapping[SmellId, RuleLevel]
) -> RuleLevel:
    """Return the level of the rule a record breaks.

    A language file passed with ``--config`` may leave a rule the
    detectors report out of its ``checked_rules``, so it states no
    level for it. Such a record keeps the default level rather than
    stopping the run with a ``KeyError``.

    Example:
        >>> record = {"smell_id": "SMELL-C3"}
        >>> str(level_of_record(record, {}))
        'error'
    """
    return levels.get(SmellId(record["smell_id"]), DEFAULT_RULE_LEVEL)


def leveled_records(
    records: Sequence[ViolationRecord], levels: Mapping[SmellId, RuleLevel]
) -> list[LeveledViolationRecord]:
    """Return each record whose rule is not ``off``, with its level.

    Example:
        >>> records = [
        ...     {"smell_id": "SMELL-H2"}, {"smell_id": "SMELL-C1"}]
        >>> levels = {SmellId("SMELL-H2"): RuleLevel.WARN,
        ...           SmellId("SMELL-C1"): RuleLevel.OFF}
        >>> [str(record["level"]) for record in leveled_records(
        ...     records, levels)]
        ['warn']
    """
    return [
        {**record, "level": level_of_record(record, levels)}
        for record in records
        if level_of_record(record, levels) != RuleLevel.OFF
    ]


def has_an_error(records: Sequence[LeveledViolationRecord]) -> bool:
    """Return True when any record breaks a rule at the ``error``
    level.

    Example:
        >>> has_an_error([{"level": RuleLevel.WARN}])
        False
    """
    return any(record["level"] == RuleLevel.ERROR for record in records)
