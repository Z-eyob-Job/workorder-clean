"""CSV reader module for workorder-clean.

Handles reading and initial validation of CSV files following the
csv-validation skill pattern.
"""

import logging
from pathlib import Path

import pandas as pd

from workorder_clean.models import ColumnMapping, ValidationResult

logger = logging.getLogger(__name__)


def read_csv(
    file_path: Path,
    column_mapping: ColumnMapping | None = None,
) -> tuple[pd.DataFrame | None, ValidationResult]:
    """Read and validate a CSV file.

    Performs validation checks in order (fail-fast on critical errors):
    1. File exists
    2. File is readable (UTF-8 encoding)
    3. Valid CSV structure (RFC 4180 compliant)
    4. Headers present
    5. No duplicate column headers
    6. Required columns exist

    Args:
        file_path: Path to the CSV file to read
        column_mapping: Optional column name mapping (defaults to standard names)

    Returns:
        Tuple of (DataFrame or None, ValidationResult).
        DataFrame is None if critical errors prevent reading.
    """
    if column_mapping is None:
        column_mapping = ColumnMapping()

    result = ValidationResult(is_valid=True)
    required_cols = column_mapping.required_columns()

    # Check 1: File exists
    if not file_path.exists():
        result.add_error(
            None, None, "FILE_NOT_FOUND", f"File '{file_path}' does not exist"
        )
        logger.error("File not found: %s", file_path)
        return None, result

    # Check 2: Read first line to check headers before pandas renames duplicates
    try:
        with open(file_path, encoding="utf-8") as f:
            first_line = f.readline().strip()
    except UnicodeDecodeError:
        result.add_error(
            None,
            None,
            "ENCODING_ERROR",
            "File is not valid UTF-8. Convert the file to UTF-8 encoding and try again.",
        )
        logger.error("Encoding error: file is not valid UTF-8")
        return None, result

    # Check 4: Headers present
    if not first_line:
        result.add_error(
            None, None, "NO_HEADERS", "CSV file has no headers"
        )
        return None, result

    # Check 5: Duplicate column headers (before pandas can rename them)
    # Simple CSV header parsing - handles quoted headers
    import csv
    header_reader = csv.reader([first_line])
    headers = next(header_reader)
    seen_headers: dict[str, int] = {}
    duplicates: list[str] = []
    for header in headers:
        if header in seen_headers:
            duplicates.append(header)
        else:
            seen_headers[header] = 1

    if duplicates:
        dup_str = ", ".join(f"'{d}'" for d in set(duplicates))
        result.add_error(
            None,
            None,
            "DUPLICATE_COLUMNS",
            f"Duplicate column headers found: {dup_str}",
        )
        logger.error("Duplicate columns: %s", duplicates)
        return None, result

    # Check 3: Try parsing full CSV
    try:
        df = pd.read_csv(file_path, encoding="utf-8", dtype=str, keep_default_na=False)
    except pd.errors.ParserError as e:
        result.add_error(
            None, None, "INVALID_CSV", f"Could not parse CSV: {e}"
        )
        logger.error("CSV parse error: %s", e)
        return None, result
    except pd.errors.EmptyDataError:
        result.add_error(
            None, None, "EMPTY_FILE", "File is empty or contains no data"
        )
        logger.error("Empty file error")
        return None, result

    # Check 6: Required columns exist
    available_cols = set(df.columns)
    missing_cols = required_cols - available_cols
    if missing_cols:
        for col in sorted(missing_cols):
            available_str = ", ".join(sorted(available_cols))
            result.add_error(
                None,
                col,
                "MISSING_COLUMN",
                f"Required column '{col}' not found. Available columns: {available_str}",
            )
        logger.error("Missing required columns: %s", missing_cols)
        return None, result

    # Record rows checked (data rows, excluding header)
    result.rows_checked = len(df)
    logger.info("Successfully read %d rows from %s", result.rows_checked, file_path)

    return df, result


def check_empty_fields(
    df: pd.DataFrame,
    column_mapping: ColumnMapping,
    result: ValidationResult,
) -> None:
    """Check for empty required fields and add warnings.

    Args:
        df: DataFrame to check
        column_mapping: Column name mapping
        result: ValidationResult to add warnings to
    """
    required_cols = column_mapping.required_columns()

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # +1 for header, +1 for 1-indexed
        for col in required_cols:
            value = row.get(col, "")
            if pd.isna(value) or str(value).strip() == "":
                result.add_warning(
                    row_num,
                    col,
                    "EMPTY_FIELD",
                    f"Required field '{col}' is empty",
                )
