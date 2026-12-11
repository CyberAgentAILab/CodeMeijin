"""Where the rule registry's files are, and reading them from disk.

``rule_registry`` and ``language_derivation`` turn JSON text into
records and read no file. This module is the part that does: it finds
``rules/`` and hands each file's text to those loaders, with the file's
path as the source every rejection names.
"""

from __future__ import annotations

from pathlib import Path

from python_quality_analysis.language_derivation import (
    LanguageFile,
    language_file_from_json_text,
)
from python_quality_analysis.rule_registry import (
    GeneralLayer,
    general_layer_from_json_text,
)

REGISTRY_DIRECTORY_NAME = "rules"
GENERAL_LAYER_FILE_NAME = "quality_rules.json"
PYTHON_LANGUAGE_FILE_NAME = "python.json"

PACKAGE_DIRECTORY = Path(__file__).resolve().parent

# src/python_quality_analysis/registry_files.py: the checkout's root is
# the directory that holds src/.
REPOSITORY_ROOT = PACKAGE_DIRECTORY.parent.parent


def registry_directory() -> Path:
    """Return the directory that holds ``rules/*.json``.

    This is the only function that knows where the registry is, so every
    reader of a registry file gets its path from here. ``rules/`` sits
    at the root of the repository checkout, outside the package, because
    no language owns it.

    The wheel build copies ``rules/`` into the package, and nothing else
    does, so a packaged copy means an installed checker, and that copy
    is the one it reads. A checkout has no packaged copy and reads the
    root's ``rules/``. The packaged copy is looked for first because in
    an installation the other path is not a checkout: three levels above
    an installed module is the interpreter's ``lib/`` directory, where a
    ``rules/`` belongs to nobody.

    Example:
        >>> (registry_directory() / GENERAL_LAYER_FILE_NAME).is_file()
        True
    """
    packaged_directory = PACKAGE_DIRECTORY / REGISTRY_DIRECTORY_NAME
    if packaged_directory.is_dir():
        return packaged_directory
    return REPOSITORY_ROOT / REGISTRY_DIRECTORY_NAME


def shipped_file_source(file_name: str) -> str:
    """Return how a rejection names one of the shipped registry files.

    The path is relative to the checkout, so a message reads the same on
    every machine.

    Example:
        >>> shipped_file_source(PYTHON_LANGUAGE_FILE_NAME)
        'rules/python.json'
    """
    return f"{REGISTRY_DIRECTORY_NAME}/{file_name}"


def shipped_general_layer() -> GeneralLayer:
    """Return the general layer, ``rules/quality_rules.json``.

    Example:
        >>> from python_quality_analysis.rule_registry import SmellId
        >>> SmellId("SMELL-C1") in shipped_general_layer().smells
        True
    """
    file_path = registry_directory() / GENERAL_LAYER_FILE_NAME
    text = file_path.read_text(encoding="utf-8")
    source = shipped_file_source(GENERAL_LAYER_FILE_NAME)
    return general_layer_from_json_text(text, source)


def language_file_from_path(
    file_path: Path, source: str, general: GeneralLayer
) -> LanguageFile:
    """Return the language file at ``file_path``, or raise naming
    ``source``.

    A missing or unreadable file raises ``OSError``; every other
    rejection is a ``ValueError`` that starts with ``source``.
    """
    text = file_path.read_text(encoding="utf-8")
    return language_file_from_json_text(text, source, general)


def shipped_python_language_file(general: GeneralLayer) -> LanguageFile:
    """Return ``rules/python.json``, checked against the general layer.

    Example:
        >>> general = shipped_general_layer()
        >>> language = shipped_python_language_file(general)
        >>> "**/*.py" in language.paths
        True
    """
    file_path = registry_directory() / PYTHON_LANGUAGE_FILE_NAME
    source = shipped_file_source(PYTHON_LANGUAGE_FILE_NAME)
    return language_file_from_path(file_path, source, general)
