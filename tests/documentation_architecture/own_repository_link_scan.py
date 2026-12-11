"""The scan that finds which checkout paths a Markdown document names
through URLs into this repository.

This module decides one question about one string. It opens no file,
and it knows nothing about which document the string came from.

The documents link to repository files outside ``docs/`` with absolute
URLs at ``main``, because MkDocs builds the site from ``docs/`` alone
and a relative link out of it breaks there. lychee does not check that
such a path exists: the repository is internal, GitHub answers 404
without a login, and lychee falls back to the GitHub API, which only
confirms the repository exists. A pull request that renames or deletes
the target therefore passes lychee, and the link breaks unnoticed.
``test_own_repository_links_resolve.py`` closes that gap by resolving
each path this scan reports in the checkout.

The scan reports the path only. A heading fragment such as
``README.md#usage`` is dropped, so a renamed heading in the target is
not caught here.
"""

import re
from urllib.parse import unquote

# ``blob`` names a file and ``tree`` names a directory; both resolve to
# a path in the checkout. A path ends where the URL ends, or where a
# fragment or a query string begins, since neither is part of the path.
# A bare URL ending a sentence is followed by punctuation that is not
# part of it, so the path never ends in the characters GitHub Flavored
# Markdown drops from the end of an autolink: ``. , : ! * _ ~``.
# A URL percent-encodes a character a path holds as is, such as a space
# as ``%20``, so the path is decoded after the fragment is cut off.
_OWN_REPOSITORY_URL = re.compile(
    r"https://github\.com/CyberAgentAILab/CodeMeijin"
    r"/(?:blob|tree)/main/"
    r"([^\s)>\]\"'`#?]*[^\s)>\]\"'`#?.,:!*_~])"
)


def own_repository_link_paths(markdown: str) -> list[str]:
    """Return the checkout path of every URL into this repository at
    ``main`` in ``markdown``, in document order.

    Example:
        >>> own_repository_link_paths(
        ...     "[config](https://github.com/"
        ...     "CyberAgentAILab/CodeMeijin"
        ...     "/blob/main/pyproject.toml#L1)"
        ... )
        ['pyproject.toml']
    """
    encoded_paths: list[str] = _OWN_REPOSITORY_URL.findall(markdown)
    return [unquote(encoded_path) for encoded_path in encoded_paths]
