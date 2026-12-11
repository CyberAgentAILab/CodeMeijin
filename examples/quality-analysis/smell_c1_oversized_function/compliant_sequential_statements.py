"""SMELL-C1 compliant counterpart: the report is split by phase.

Applies T1 (long function decomposition): `compute_sales_metrics` and
`format_metric_lines` are independently testable utilities, and
`build_sales_report` is an orchestrator that exposes the data flow via
named intermediate variables.
"""

from typing import NamedTuple


class SalesMetrics(NamedTuple):
    """Revenue statistics for the days recorded in a sales report.

    Example:
        >>> SalesMetrics(30.0, 2, 15.0, 20.0, 10.0, 10.0).days
        2
    """

    total: float
    days: int
    average: float
    peak: float
    low: float
    spread: float


def compute_sales_metrics(daily_totals: list[float]) -> SalesMetrics:
    """Calculate sales metrics for a nonempty list of daily totals.

    Example:
        >>> compute_sales_metrics([10.0, 20.0]).average
        15.0
    """
    total = sum(daily_totals)
    return SalesMetrics(
        total=total,
        days=len(daily_totals),
        average=total / len(daily_totals),
        peak=max(daily_totals),
        low=min(daily_totals),
        spread=max(daily_totals) - min(daily_totals),
    )


def format_metric_lines(metrics: SalesMetrics) -> list[str]:
    """Format the six lines of sales figures for the report.

    Example:
        >>> metrics = SalesMetrics(30.0, 2, 15.0, 20.0, 10.0, 10.0)
        >>> format_metric_lines(metrics)[1]
        'Days recorded: 2'
    """
    return [
        f"Total revenue: {metrics.total:.2f}",
        f"Days recorded: {metrics.days}",
        f"Daily average: {metrics.average:.2f}",
        f"Best day: {metrics.peak:.2f}",
        f"Worst day: {metrics.low:.2f}",
        f"Spread: {metrics.spread:.2f}",
    ]


def build_sales_report(daily_totals: list[float]) -> str:
    metrics = compute_sales_metrics(daily_totals)
    metric_lines = format_metric_lines(metrics)
    header = "Sales Report"
    separator = "=" * len(header)
    footer = "-" * len(header)
    return "\n".join([header, separator, *metric_lines, footer])
