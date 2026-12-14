# markdown-structure

`markdown-structure` parses GitHub Flavored Markdown into a Python element
tree so you can inspect headings, links, and other rendered elements. It
requires Python 3.13 or later.

## Install from a CodeMeijin release tag

Choose a [CodeMeijin release tag](https://github.com/CyberAgentAILab/CodeMeijin/tags)
that contains `packages/markdown-structure/`. Replace `vX.Y.Z` with that
tag in the installation command. The package version matches the tag without
the leading `v`.

<!-- not executed: requires a published CodeMeijin tag -->
<!-- pytest.mark.skip -->
```sh
python -m pip install 'markdown-structure @ git+https://github.com/CyberAgentAILab/CodeMeijin.git@vX.Y.Z#subdirectory=packages/markdown-structure'
```

## Read headings from Markdown

Import the helpers from `markdown_structure.rendered_tree`.

```python
from markdown_structure.rendered_tree import headings, rendered_tree, visible_text

tree = rendered_tree("# Setup\n\n## Install\n")
titles = [visible_text(heading) for heading in headings(tree)]
assert titles == ["Setup", "Install"]
```
