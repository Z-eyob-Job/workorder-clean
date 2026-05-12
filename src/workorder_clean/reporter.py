"""Summary report generation module for workorder-clean.

Generates summary reports in various formats per FR-7.
"""

import json
from dataclasses import dataclass, field

import pandas as pd

from workorder_clean.models import Category, Status


@dataclass
class SummaryReport:
    """Summary report data structure.

    Attributes:
        total: Total work order count (AC-7.1)
        by_status: Count by status (AC-7.2)
        by_category: Count by category (AC-7.3)
        invalid_dates: Count of invalid dates (AC-7.4)
    """

    total: int = 0
    by_status: dict[str, int] = field(default_factory=dict)
    by_category: dict[str, int] = field(default_factory=dict)
    invalid_dates: int = 0

    def __post_init__(self) -> None:
        """Initialize default counts."""
        # Initialize all statuses to 0
        if not self.by_status:
            self.by_status = {s.value: 0 for s in Status}
        # Initialize all categories to 0
        if not self.by_category:
            self.by_category = {c.value: 0 for c in Category}


def generate_summary(
    df: pd.DataFrame,
    status_col: str = "status",
    category_col: str = "category",
    date_col: str = "date",
) -> SummaryReport:
    """Generate a summary report from a cleaned DataFrame.

    Args:
        df: Cleaned DataFrame with normalized status and category columns
        status_col: Name of the status column
        category_col: Name of the category column
        date_col: Name of the date column

    Returns:
        SummaryReport with counts
    """
    report = SummaryReport()
    report.total = len(df)

    if report.total == 0:
        return report

    # Count by status (AC-7.2)
    if status_col in df.columns:
        status_counts = df[status_col].value_counts()
        for status in Status:
            report.by_status[status.value] = int(status_counts.get(status.value, 0))

    # Count by category (AC-7.3)
    if category_col in df.columns:
        category_counts = df[category_col].value_counts()
        for category in Category:
            report.by_category[category.value] = int(
                category_counts.get(category.value, 0)
            )

    # Count invalid dates (AC-7.4)
    if date_col in df.columns:
        report.invalid_dates = int((df[date_col] == "INVALID_DATE").sum())

    return report


def format_report_text(report: SummaryReport) -> str:
    """Format summary report as text.

    Args:
        report: SummaryReport to format

    Returns:
        Formatted text report
    """
    lines = [
        "Work Order Summary Report",
        "=========================",
        "",
        f"Total Work Orders: {report.total}",
        "",
        "By Status:",
    ]

    # Status counts with alignment
    max_status_len = max(len(s) for s in report.by_status.keys())
    for status, count in report.by_status.items():
        lines.append(f"  {status}:{' ' * (max_status_len - len(status) + 1)}{count}")

    lines.append("")
    lines.append("By Category:")

    # Category counts with alignment
    max_cat_len = max(len(c) for c in report.by_category.keys())
    for category, count in report.by_category.items():
        lines.append(f"  {category}:{' ' * (max_cat_len - len(category) + 1)}{count}")

    lines.append("")
    lines.append("Data Quality:")
    lines.append(f"  Invalid Dates: {report.invalid_dates}")

    return "\n".join(lines)


def format_report_json(report: SummaryReport) -> str:
    """Format summary report as JSON.

    Args:
        report: SummaryReport to format

    Returns:
        JSON string
    """
    data = {
        "total": report.total,
        "by_status": report.by_status,
        "by_category": report.by_category,
        "data_quality": {"invalid_dates": report.invalid_dates},
    }
    return json.dumps(data, indent=2)


def format_report_csv(report: SummaryReport) -> str:
    """Format summary report as CSV.

    Args:
        report: SummaryReport to format

    Returns:
        CSV string
    """
    lines = ["metric,category,count"]

    lines.append(f"total,,{report.total}")

    for status, count in report.by_status.items():
        lines.append(f"status,{status},{count}")

    for category, count in report.by_category.items():
        lines.append(f"category,{category},{count}")

    lines.append(f"data_quality,invalid_dates,{report.invalid_dates}")

    return "\n".join(lines)


def format_report(report: SummaryReport, fmt: str = "text") -> str:
    """Format summary report in specified format.

    Args:
        report: SummaryReport to format
        fmt: Output format - "text", "json", or "csv"

    Returns:
        Formatted report string
    """
    if fmt == "json":
        return format_report_json(report)
    elif fmt == "csv":
        return format_report_csv(report)
    else:
        return format_report_text(report)
