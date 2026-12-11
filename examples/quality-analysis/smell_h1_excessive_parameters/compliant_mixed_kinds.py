"""SMELL-H1 compliant counterpart: layout and styling separated.

Applies T14 (function decomposition by responsibility): styling the
canvas and building the chart from data are different jobs, so each
function keeps a narrow signature.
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


def style_canvas(
    width: int = 800,
    height: int = 600,
    theme: str = "light",
    grid: bool = True,
) -> CanvasStyle:
    return CanvasStyle(width, height, theme, grid)


def build_chart(data: list[object], title: str, canvas: CanvasStyle) -> Chart:
    label = f"{title} ({len(data)} points)"
    return Chart(canvas, label, list(data))
