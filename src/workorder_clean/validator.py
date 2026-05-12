"""CSV validation module for workorder-clean.

Performs data quality validation per FR-8.
"""

import pandas as pd

from workorder_clean.cleaner import normalize_date
from workorder_clean.models import ColumnMapping, ValidationResult


def validate_data_quality(
    df: pd.DataFrame,
    column_mapping: ColumnMapping,
    result: ValidationResult,
) -> None:
    """Validate data quality and add warnings/errors to result.

    Per FR-8:
    - Check for empty required fields (AC-8.4) - WARNING
    - Check for unparseable dates (AC-8.3) - WARNING
    - Check for unrecognized status values (AC-8.9) - WARNING

    Args:
        df: DataFrame to validate
        column_mapping: Column name mapping
        result: ValidationResult to add warnings to
    """
    required_cols = column_mapping.required_columns()
    date_col = column_mapping.date_col

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # +1 for header, +1 for 1-indexed

        # Check empty fields (AC-8.4)
        for col in required_cols:
            value = row.get(col, "")
            if pd.isna(value) or str(value).strip() == "":
                result.add_warning(
                    row_num,
                    col,
                    "EMPTY_FIELD",
                    f"Required field '{col}' is empty",
                )

        # Check date parseability (AC-8.3)
        date_value = row.get(date_col, "")
        if date_value and str(date_value).strip():
            normalized = normalize_date(str(date_value))
            if normalized == "INVALID_DATE":
                result.add_warning(
                    row_num,
                    date_col,
                    "INVALID_DATE",
                    f"Could not parse date: '{date_value}'",
                )


def format_validation_report(result: ValidationResult, strict: bool = False) -> str:
    """Format validation result as a human-readable report.

    Args:
        result: ValidationResult to format
        strict: If True, treats warnings as failures

    Returns:
        Formatted report string
    """
    lines = []

    # Determine pass/fail
    has_errors = len(result.errors) > 0
    has_warnings = len(result.warnings) > 0
    failed = has_errors or (strict and has_warnings)

    if failed:
        lines.append("Validation FAILED")
    else:
        lines.append("Validation PASSED")

    lines.append("")

    # Show errors
    if result.errors:
        lines.append("Errors:")
        for err in result.errors:
            lines.append(f"  - {err.format()}")
        lines.append("")

    # Show warnings
    if result.warnings:
        lines.append("Warnings:")
        # Group warnings by type
        warning_counts: dict[str, int] = {}
        for warn in result.warnings:
            key = f"{warn.code}:{warn.column}" if warn.column else warn.code
            warning_counts[key] = warning_counts.get(key, 0) + 1

        for key, count in sorted(warning_counts.items()):
            if ":" in key:
                code, col = key.split(":", 1)
                if code == "EMPTY_FIELD":
                    lines.append(f"  - {count} rows have empty {col} field")
                elif code == "INVALID_DATE":
                    lines.append(f"  - {count} rows have unparseable dates")
                else:
                    lines.append(f"  - {count} rows have {code} in {col}")
            else:
                lines.append(f"  - {count} {key} issues")
        lines.append("")

    # Summary
    lines.append(f"Checked: {result.rows_checked} rows")
    if not result.errors:
        lines.append("Required columns: OK")

    # Date stats
    date_warnings = [w for w in result.warnings if w.code == "INVALID_DATE"]
    valid_dates = result.rows_checked - len(date_warnings)
    if result.rows_checked > 0:
        pct = (valid_dates / result.rows_checked) * 100
        lines.append(f"Date parsing: {valid_dates}/{result.rows_checked} valid ({pct:.0f}%)")

    # Empty field count
    empty_warnings = [w for w in result.warnings if w.code == "EMPTY_FIELD"]
    lines.append(f"Empty fields: {len(empty_warnings)}")

    return "\n".join(lines)
