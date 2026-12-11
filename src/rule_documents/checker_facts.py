"""Read the checker facts a generated document names from their
owners.

The quality-fix skill and the checker README tell a reader which
command to run, which flags to pass, how to read the report and what
each exit status means. Each of these is set in the checker's code, so
the document names it through a marker this module fills. A rename that
removes a fact raises here, so the generator stops instead of writing a
document that names the old one.
"""

import dataclasses
import json
import tomllib
import typing
from collections.abc import Collection, Mapping

from python_quality_analysis.analysis_budgets import (
    SHIPPED_FILE_NAME as BUDGETS_FILE_NAME,
)
from python_quality_analysis.analysis_budgets import AnalysisBudgets
from python_quality_analysis.analyze_call_graph import (
    FAILING_SEVERITIES,
    NO_FUNCTIONS_FOUND_EXIT_CODE,
    CallGraphSettings,
)
from python_quality_analysis.analyze_call_graph import (
    VIOLATIONS_FOUND_EXIT_CODE as CALL_GRAPH_VIOLATIONS_EXIT_CODE,
)
from python_quality_analysis.argument_rejection import (
    REJECTED_ARGUMENT_EXIT_CODE,
    REJECTION_PREFIX,
)
from python_quality_analysis.check_quality import (
    FIX_LABEL,
    VIOLATIONS_FOUND_EXIT_CODE,
    QualityCheckSettings,
)
from python_quality_analysis.claude_code_hook import (
    VIOLATION_FEEDBACK_EXIT_CODE,
)
from python_quality_analysis.guideline_version import (
    reject_a_guideline_version_mismatch,
)
from python_quality_analysis.json_report import VIOLATIONS_KEY
from python_quality_analysis.language_derivation import (
    DEFAULT_RULE_LEVEL,
    GUIDELINE_VERSION_KEY,
    LEVELS_KEY,
    GuidelineVersion,
    RuleLevel,
)
from python_quality_analysis.report_records import (
    LeveledViolationRecord,
    ViolationRecord,
)
from python_quality_analysis.statement_counting import (
    VIOLATIONS_FOUND_EXIT_CODE as STATEMENT_COUNT_VIOLATIONS_EXIT_CODE,
)
from python_quality_analysis.statement_counting import (
    StatementCountSettings,
)

CHECK_QUALITY_ENTRY_POINT = "python_quality_analysis.check_quality:main"
CALL_GRAPH_ENTRY_POINT = "python_quality_analysis.analyze_call_graph:main"
STATEMENT_COUNT_ENTRY_POINT = "python_quality_analysis.statement_counting:main"
HOOK_ENTRY_POINT = "python_quality_analysis.claude_code_hook:main"
# The README shows a mismatch for a copy one release behind the checker.
MISMATCH_EXAMPLE_SOURCE = "config/python-rules.json"
MISMATCH_EXAMPLE_STATED = "10.1.0"
MISMATCH_EXAMPLE_CHECKER = "10.2.0"


def cli_flag(settings: type, field_name: str) -> str:
    """Return the flag tyro gives one field of a settings dataclass.

    Example:
        >>> cli_flag(QualityCheckSettings, "project_root")
        '--project-root'
        >>> cli_flag(QualityCheckSettings, "skip")
        Traceback (most recent call last):
        ValueError: QualityCheckSettings has no field skip
    """
    names = {field.name for field in dataclasses.fields(settings)}
    if field_name not in names:
        raise ValueError(f"{settings.__name__} has no field {field_name}")
    return f"--{field_name.replace('_', '-')}"


def flag_with_value(settings: type, field_name: str, value: str) -> str:
    """Return a flag and one of the literal values its field accepts.

    Example:
        >>> flag_with_value(QualityCheckSettings, "format", "json")
        '--format json'
        >>> flag_with_value(QualityCheckSettings, "format", "xml")
        Traceback (most recent call last):
        ValueError: --format does not accept xml
    """
    flag = cli_flag(settings, field_name)
    accepted = typing.get_args(typing.get_type_hints(settings)[field_name])
    if value not in accepted:
        raise ValueError(f"{flag} does not accept {value}")
    return f"{flag} {value}"


def record_field(name: str) -> str:
    """Return the name of a field every violation record holds.

    Example:
        >>> record_field("fix_ref")
        'fix_ref'
        >>> record_field("fix")
        Traceback (most recent call last):
        ValueError: ViolationRecord has no field fix
    """
    if name not in ViolationRecord.__annotations__:
        raise ValueError(f"ViolationRecord has no field {name}")
    return name


def leveled_record_field(name: str) -> str:
    """Return the name of a field only a ``check-quality`` record
    holds.

    Example:
        >>> leveled_record_field("level")
        'level'
        >>> leveled_record_field("severity")
        Traceback (most recent call last):
        ValueError: severity is no field only check-quality records hold
    """
    only_leveled = set(LeveledViolationRecord.__annotations__) - set(
        ViolationRecord.__annotations__
    )
    if name not in only_leveled:
        raise ValueError(f"{name} is no field only check-quality records hold")
    return name


def level_markers() -> Mapping[str, str]:
    """Return the markers that name the levels a checked rule takes.

    Example:
        >>> level_markers()["<!-- level-warn -->"]
        'warn'
    """
    return {
        "<!-- field-level -->": leveled_record_field("level"),
        "<!-- levels-key -->": LEVELS_KEY,
        "<!-- level-error -->": RuleLevel.ERROR.value,
        "<!-- level-warn -->": RuleLevel.WARN.value,
        "<!-- level-off -->": RuleLevel.OFF.value,
        "<!-- default-level -->": DEFAULT_RULE_LEVEL.value,
    }


def console_script_for(entry_point: str, pyproject_text: str) -> str:
    """Return the console script that ``pyproject.toml`` points at an
    entry point.

    Example:
        >>> pyproject = '[project.scripts]\\nlint = "pkg.cli:main"\\n'
        >>> console_script_for("pkg.cli:main", pyproject)
        'lint'
        >>> console_script_for("pkg.other:main", pyproject)
        Traceback (most recent call last):
        ValueError: no console script runs pkg.other:main
    """
    scripts = tomllib.loads(pyproject_text)["project"]["scripts"]
    names: list[str] = [
        name for name, target in scripts.items() if target == entry_point
    ]
    if not names:
        raise ValueError(f"no console script runs {entry_point}")
    return names[0]


def quality_fix_markers(pyproject_text: str) -> Mapping[str, str]:
    """Return each checker marker of the quality-fix prose, filled.

    Example:
        >>> from python_quality_analysis.registry_files import (
        ...     REPOSITORY_ROOT)
        >>> pyproject = (REPOSITORY_ROOT / "pyproject.toml").read_text()
        >>> quality_fix_markers(pyproject)["<!-- json-format-flag -->"]
        '--format json'
    """
    return {
        "<!-- check-command -->": console_script_for(
            CHECK_QUALITY_ENTRY_POINT, pyproject_text
        ),
        "<!-- json-format-flag -->": flag_with_value(
            QualityCheckSettings, "format", "json"
        ),
        "<!-- exclude-flag -->": cli_flag(QualityCheckSettings, "exclude"),
        "<!-- report-key -->": VIOLATIONS_KEY,
        "<!-- field-severity -->": record_field("severity"),
        "<!-- field-smell-id -->": record_field("smell_id"),
        "<!-- field-fix-ref -->": record_field("fix_ref"),
        "<!-- violations-exit -->": str(VIOLATIONS_FOUND_EXIT_CODE),
        "<!-- rejected-exit -->": str(REJECTED_ARGUMENT_EXIT_CODE),
        "<!-- field-level -->": leveled_record_field("level"),
        "<!-- level-warn -->": RuleLevel.WARN.value,
    }


def shared_value(values: Collection[object], fact: str) -> str:
    """Return the one value several owners agree on, as text.

    One sentence can name a fact for several programs, such as one
    flag all three tools accept. The sentence is true only while every
    owner holds the same value, so a disagreement stops the generator.

    Example:
        >>> shared_value([1, 1], "exit statuses")
        '1'
        >>> shared_value([1, 3], "exit statuses")
        Traceback (most recent call last):
        ValueError: exit statuses differ: ['1', '3']
    """
    distinct = sorted({str(value) for value in values})
    if len(distinct) != 1:
        raise ValueError(f"{fact} differ: {distinct}")
    return distinct[0]


def listed_record_fields() -> str:
    """Return every violation record field, as an English list.

    Example:
        >>> listed_record_fields().endswith("and `fix_ref`")
        True
    """
    fields = [f"`{name}`" for name in ViolationRecord.__annotations__]
    return f"{', '.join(fields[:-1])} and {fields[-1]}"


def release_version(pyproject_text: str) -> str:
    """Return the version ``pyproject.toml`` states for the package.

    release-please writes the same version into ``pyproject.toml`` and
    into the release-tag blocks of the checker README, so a README
    generated from this value agrees with a release PR.

    Example:
        >>> release_version('[project]\\nversion = "1.2.3"\\n')
        '1.2.3'
    """
    version: str = tomllib.loads(pyproject_text)["project"]["version"]
    return version


def checker_readme_markers(pyproject_text: str) -> Mapping[str, str]:
    """Return each marker of the checker README prose, filled.

    Example:
        >>> from python_quality_analysis.registry_files import (
        ...     REPOSITORY_ROOT)
        >>> pyproject = (REPOSITORY_ROOT / "pyproject.toml").read_text()
        >>> checker_readme_markers(pyproject)["<!-- count-command -->"]
        'count-statements'
    """
    return {
        "<!-- check-command -->": console_script_for(
            CHECK_QUALITY_ENTRY_POINT, pyproject_text
        ),
        "<!-- call-graph-command -->": console_script_for(
            CALL_GRAPH_ENTRY_POINT, pyproject_text
        ),
        "<!-- count-command -->": console_script_for(
            STATEMENT_COUNT_ENTRY_POINT, pyproject_text
        ),
        "<!-- hook-command -->": console_script_for(
            HOOK_ENTRY_POINT, pyproject_text
        ),
        "<!-- release-version -->": release_version(pyproject_text),
        "<!-- exclude-flag -->": cli_flag(QualityCheckSettings, "exclude"),
        "<!-- config-flag -->": cli_flag(QualityCheckSettings, "config"),
        "<!-- budgets-flag -->": cli_flag(QualityCheckSettings, "budgets"),
        "<!-- max-depth-flag -->": shared_value(
            [
                cli_flag(QualityCheckSettings, "max_depth"),
                cli_flag(CallGraphSettings, "max_depth"),
            ],
            "max_depth flags",
        ),
        "<!-- json-format-flag -->": shared_value(
            [
                flag_with_value(settings, "format", "json")
                for settings in (
                    QualityCheckSettings,
                    CallGraphSettings,
                    StatementCountSettings,
                )
            ],
            "JSON format flags",
        ),
        "<!-- report-key -->": VIOLATIONS_KEY,
        "<!-- record-fields -->": listed_record_fields(),
        "<!-- field-fix-ref -->": record_field("fix_ref"),
        "<!-- violations-exit -->": shared_value(
            [VIOLATIONS_FOUND_EXIT_CODE, STATEMENT_COUNT_VIOLATIONS_EXIT_CODE],
            "violation exit statuses",
        ),
        "<!-- call-graph-exit -->": shared_value(
            [CALL_GRAPH_VIOLATIONS_EXIT_CODE, NO_FUNCTIONS_FOUND_EXIT_CODE],
            "call graph exit statuses",
        ),
        "<!-- failing-severities -->": " or ".join(FAILING_SEVERITIES),
        "<!-- rejected-exit -->": str(REJECTED_ARGUMENT_EXIT_CODE),
        "<!-- hook-exit -->": str(VIOLATION_FEEDBACK_EXIT_CODE),
        "<!-- fix-label -->": FIX_LABEL,
        "<!-- guideline-version-key -->": GUIDELINE_VERSION_KEY,
        "<!-- version-mismatch-error -->": version_mismatch_error(
            MISMATCH_EXAMPLE_SOURCE,
            MISMATCH_EXAMPLE_STATED,
            MISMATCH_EXAMPLE_CHECKER,
        ),
        "<!-- budgets-file -->": BUDGETS_FILE_NAME,
        "<!-- max-depth-key -->": budget_field("max_depth"),
        **level_markers(),
    }


def budget_field(name: str) -> str:
    """Return the name of a member every budgets file holds.

    Example:
        >>> budget_field("max_depth")
        'max_depth'
        >>> budget_field("depth")
        Traceback (most recent call last):
        ValueError: AnalysisBudgets has no field depth
    """
    if name not in AnalysisBudgets._fields:
        raise ValueError(f"AnalysisBudgets has no field {name}")
    return name


def version_mismatch_error(
    source: str, stated: str, checker_version: str
) -> str:
    """Return the error a checker prints for a file of another release.

    Example:
        >>> error = version_mismatch_error("a.json", "1.0.0", "2.0.0")
        >>> error.startswith("error: a.json is written for guideline")
        True
        >>> version_mismatch_error("a.json", "1.0.0", "1.0.0")
        Traceback (most recent call last):
        ValueError: a.json: version 1.0.0 is no mismatch
    """
    try:
        reject_a_guideline_version_mismatch(
            GuidelineVersion(stated), source, checker_version
        )
    except ValueError as mismatch:
        return f"{REJECTION_PREFIX}{mismatch}"
    raise ValueError(f"{source}: version {stated} is no mismatch")


def post_tool_use_hook_member(settings_text: str, member: str) -> str:
    """Return a member of the one PostToolUse hook a settings file
    registers.

    ``matcher`` is read from the entry; any other member is read from
    the entry's one hook.

    Example:
        >>> settings = (
        ...     '{"hooks": {"PostToolUse": [{"matcher": "Edit",'
        ...     ' "hooks": [{"type": "command", "timeout": 30}]}]}}')
        >>> post_tool_use_hook_member(settings, "matcher")
        'Edit'
        >>> post_tool_use_hook_member(settings, "timeout")
        '30'
    """
    (entry,) = json.loads(settings_text)["hooks"]["PostToolUse"]
    (hook,) = entry["hooks"]
    return str({**hook, "matcher": entry["matcher"]}[member])
