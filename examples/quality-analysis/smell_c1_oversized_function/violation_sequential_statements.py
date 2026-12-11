"""SMELL-C1 violation: one function does everything in a flat sequence.

`build_sales_report` computes six metrics, formats them, and assembles
the document in one body. Nothing encloses anything, so the depth stays
1 and SMELL-H2 sees nothing; what the shape costs is steps. The body
holds twelve against a limit of ten: eleven assignments and the
`return`. See `compliant_sequential_statements.py` for the split (T1:
long function decomposition).
"""


def build_sales_report(daily_totals: list[float]) -> str:
    total = sum(daily_totals)
    day_count = len(daily_totals)
    average = total / day_count
    peak = max(daily_totals)
    low = min(daily_totals)
    spread = peak - low
    header = "Sales Report"
    metric_lines = [
        f"Total revenue: {total:.2f}",
        f"Days recorded: {day_count}",
        f"Daily average: {average:.2f}",
        f"Best day: {peak:.2f}",
        f"Worst day: {low:.2f}",
        f"Spread: {spread:.2f}",
    ]
    body = "\n".join(metric_lines)
    separator = "=" * len(header)
    footer = "-" * len(header)
    return "\n".join([header, separator, body, footer])
