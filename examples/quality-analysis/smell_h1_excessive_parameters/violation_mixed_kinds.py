"""SMELL-H1 violation: defaults and keyword-only parameters count too.

`render_chart` takes four positional parameters plus two keyword-only
ones — six in total. Default values do not reduce the count: callers
still have to understand every knob. See `compliant_mixed_kinds.py`.
"""

from typing import NamedTuple


class CanvasStyle(NamedTuple):
    width: int
    height: int
    theme: str
    grid: bool


class Chart(NamedTuple):
    canvas: CanvasStyle
    label: str
    points: list[object]


def render_chart(
    data: list[object],
    title: str,
    width: int = 800,
    height: int = 600,
    *,
    theme: str = "light",
    grid: bool = True,
) -> Chart:
    canvas = CanvasStyle(width, height, theme, grid)
    label = f"{title} ({len(data)} points)"
    return Chart(canvas, label, list(data))
