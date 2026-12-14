"""The element tree of a Markdown document, as GitHub renders it.

cmark-gfm is the renderer GitHub uses, so the tree holds the headings,
links and tables a reader sees on GitHub. Its output is parsed with
``xml.etree.ElementTree``, which returns the whole tree at once.
``html.parser`` was rejected: it reports elements only through
callbacks, so a parser built on it keeps a list it appends to after
construction (SMELL-C3).

The output is well-formed XML only while ``CMARK_OPT_UNSAFE`` is off.
Without it, cmark-gfm writes every attribute in quotes, closes every
empty element such as ``<img />``, escapes ``&``, ``<`` and ``>``, and
replaces raw HTML with a comment. With it, raw HTML reaches the output
as written, and HTML need not be XML.
"""

from xml.etree import ElementTree

import cmarkgfm
from cmarkgfm.cmark import Options

# The output is a sequence of block elements, and XML needs one root.
ROOT_TAG = "body"
# cmark-gfm writes this comment in place of each piece of raw HTML.
RAW_HTML_COMMENT = " raw HTML omitted "
HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")
SOURCE_POSITION_ATTRIBUTE = "data-sourcepos"


def rendered_tree(markdown: str) -> ElementTree.Element:
    """Return the root of ``markdown`` rendered by cmark-gfm.

    Each block element carries the source lines it spans in a
    ``data-sourcepos`` attribute, which ``source_lines`` reads. Comments
    stay in the tree, so raw HTML can be found where it was dropped.

    Example:
        >>> tree = rendered_tree("# Title\\n\\nSee [x](x.md).")
        >>> [element.tag for element in tree]
        ['h1', 'p']
        >>> tree.find("p/a").get("href")
        'x.md'
    """
    html = cmarkgfm.github_flavored_markdown_to_html(
        markdown, options=Options.CMARK_OPT_SOURCEPOS
    )
    builder = ElementTree.TreeBuilder(insert_comments=True)
    parser = ElementTree.XMLParser(target=builder)
    parser.feed(f"<{ROOT_TAG}>{html}</{ROOT_TAG}>")
    return parser.close()


def source_lines(element: ElementTree.Element) -> range:
    """Return the source line numbers a block element spans.

    cmark-gfm writes the span as ``first:column-last:column``. A block
    that ends with a blank line ends at column 0 of the next line.

    Example:
        >>> table = rendered_tree("text\\n\\n| a |\\n|---|\\n| b |\\n")
        >>> source_lines(table.find("table"))
        range(3, 6)
    """
    start, _, end = element.attrib[SOURCE_POSITION_ATTRIBUTE].partition("-")
    first_line = int(start.partition(":")[0])
    last_line = int(end.partition(":")[0])
    return range(first_line, last_line + 1)


def is_block(element: ElementTree.Element) -> bool:
    """Return whether an element is a block, such as a paragraph or a
    list item, rather than inline markup inside one.

    cmark-gfm gives a source position to each block and to no inline
    element.

    Example:
        >>> paragraph = rendered_tree("Some *text*.").find("p")
        >>> [is_block(paragraph), is_block(paragraph.find("em"))]
        [True, False]
    """
    return SOURCE_POSITION_ATTRIBUTE in element.attrib


def visible_text(element: ElementTree.Element) -> str:
    """Return the text a reader sees in an element, without its tags.

    The comment cmark-gfm leaves in place of raw HTML shows nothing.
    ``Element.itertext`` is not used: it yields that comment's text.

    Example:
        >>> heading = rendered_tree("# T1: `x` *y* <br>").find("h1")
        >>> visible_text(heading)
        'T1: x y '
    """
    if not isinstance(element.tag, str):
        return ""
    pieces = [
        element.text or "",
        *(visible_text(child) + (child.tail or "") for child in element),
    ]
    return "".join(pieces)


def headings(tree: ElementTree.Element) -> list[ElementTree.Element]:
    """Return every heading in the tree, of any level, in order.

    Example:
        >>> tree = rendered_tree("# A\\n```\\n# not\\n```\\n### B")
        >>> [visible_text(heading) for heading in headings(tree)]
        ['A', 'B']
    """
    return [element for element in tree.iter() if element.tag in HEADING_TAGS]


def has_raw_html(tree: ElementTree.Element) -> bool:
    """Return whether the Markdown held raw HTML that cmark-gfm
    dropped.

    Example:
        >>> has_raw_html(rendered_tree("a <br> b"))
        True
        >>> has_raw_html(rendered_tree("a `<br>` b"))
        False
    """
    # A comment's tag is the ElementTree.Comment factory, not a string,
    # though the type stubs declare every tag a string.
    return any(
        not isinstance(element.tag, str) and element.text == RAW_HTML_COMMENT
        for element in tree.iter()
    )
