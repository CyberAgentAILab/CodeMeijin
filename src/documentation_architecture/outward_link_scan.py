"""Find links and images that refer outside a Markdown directory."""

import re
from collections.abc import Callable
from html.parser import HTMLParser
from pathlib import PurePosixPath
from posixpath import normpath
from urllib.parse import urlsplit

import cmarkgfm
from cmarkgfm.cmark import Options

# Reject paths written from outside even when they resolve back inside.
OUTWARD_PREFIXES = ("../", "/")
PARENT_DIRECTORY = ".."
URL_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
# Resolve encoded dots while preserving encoded path separators.
URL_DOT_ESCAPE = re.compile(r"%2e", re.IGNORECASE)
# The attribute that holds the target of each element a link renders
# to: a link, or an image.
TARGET_ATTRIBUTE_OF_TAG = {"a": "href", "img": "src"}


class _LinkTargetParser(HTMLParser):
    """Send link and image targets to a callback in document order."""

    def __init__(self, record_target: Callable[[str], None]) -> None:
        super().__init__()
        self._record_target = record_target

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        target_attribute = TARGET_ATTRIBUTE_OF_TAG.get(tag)
        if target_attribute is None:
            return
        target = next(
            (value for name, value in attrs if name == target_attribute), None
        )
        if target is not None:
            self._record_target(target)


def _is_outward(target: str, document_directory: PurePosixPath) -> bool:
    if target.startswith("/"):
        return True
    if URL_SCHEME.match(target):
        return False
    relative_path = URL_DOT_ESCAPE.sub(".", urlsplit(target).path)
    if relative_path.startswith(OUTWARD_PREFIXES):
        return True
    resolved_path = normpath(document_directory / relative_path)
    return resolved_path == PARENT_DIRECTORY or resolved_path.startswith("../")


def outward_link_targets(
    markdown: str, document_directory: PurePosixPath = PurePosixPath(".")
) -> list[str]:
    """Return every target in ``markdown`` that points out of the
    directory, in document order.

    ``document_directory`` is the document's parent relative to the
    directory being checked.

    Example:
        >>> outward_link_targets("[a](../a) [b](b) `[c](../c)`")
        ['../a']
    """
    # The link targets are lost when the renderer omits raw HTML.
    html = cmarkgfm.github_flavored_markdown_to_html(
        markdown, options=Options.CMARK_OPT_UNSAFE
    )
    targets: list[str] = []
    parser = _LinkTargetParser(targets.append)
    parser.feed(html)
    parser.close()
    return [
        target
        for target in targets
        if _is_outward(target.strip(), document_directory)
    ]
