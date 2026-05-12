# CSV Validation Skill

## When to Use

Apply this skill whenever:
- Reading a CSV file in any command (clean, summary, validate)
- Before any data transformation or processing
- When reporting data quality issues to users

All three CLI commands share this validation layer - never skip it.

## Required Validation Checks

Run these checks in order (fail-fast on critical errors):

1. **File exists** - Critical, blocks all processing
2. **File is readable** - Critical, check permissions and encoding (UTF-8)
3. **Valid CSV structure** - Critical, must parse without exceptions
4. **Headers present** - Critical, first row must be column names
5. **Required columns exist** - Critical, check: date, address, status, description
6. **No completely empty rows** - Warning, skip and log
7. **Required fields not empty** - Warning, track count per column
8. **Date format parseable** - Warning, track unparseable count

## ValidationResult Dataclass

```python
from dataclasses import dataclass, field

@dataclass
class ValidationError:
    row: int | None  # None for file-level errors
    column: str | None
    code: str  # e.g., "MISSING_COLUMN", "INVALID_DATE"
    message: str

@dataclass
class ValidationResult:
    is_valid: bool
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)
    rows_checked: int = 0

    def add_error(self, row: int | None, column: str | None, code: str, message: str) -> None:
        self.errors.append(ValidationError(row, column, code, message))
        self.is_valid = False

    def add_warning(self, row: int | None, column: str | None, code: str, message: str) -> None:
        self.warnings.append(ValidationError(row, column, code, message))
```

## Standard Error Message Format

Pattern: `[ROW:COL] CODE - Expected X, got Y`

```
# File-level (no row/col)
FILE_NOT_FOUND - File 'orders.csv' does not exist
INVALID_CSV - Could not parse CSV: unexpected EOF at line 45

# Column-level (no row)
MISSING_COLUMN - Required column 'status' not found in headers

# Cell-level (row + col)
[Row 15:date] INVALID_DATE - Expected date format (YYYY-MM-DD, MM/DD/YYYY), got '2024-13-45'
[Row 23:status] EMPTY_FIELD - Required field 'status' is empty
```

## Code Template

```python
import pandas as pd
from pathlib import Path

def validate_csv(
    file_path: Path,
    date_col: str = "date",
    address_col: str = "address",
    status_col: str = "status",
    description_col: str = "description",
) -> ValidationResult:
    """Validate a work order CSV file for structure and data quality."""
    result = ValidationResult(is_valid=True)
    required_cols = {date_col, address_col, status_col, description_col}

    # Check file exists
    if not file_path.exists():
        result.add_error(None, None, "FILE_NOT_FOUND", f"File '{file_path}' does not exist")
        return result

    # Try parsing CSV
    try:
        df = pd.read_csv(file_path, encoding="utf-8")
    except UnicodeDecodeError:
        result.add_error(None, None, "ENCODING_ERROR", "File is not valid UTF-8")
        return result
    except pd.errors.ParserError as e:
        result.add_error(None, None, "INVALID_CSV", f"Could not parse CSV: {e}")
        return result

    # Check required columns
    missing = required_cols - set(df.columns)
    for col in missing:
        result.add_error(None, col, "MISSING_COLUMN", f"Required column '{col}' not found")
    if missing:
        return result  # Cannot continue without required columns

    result.rows_checked = len(df)

    # Check for empty rows and required fields
    for idx, row in df.iterrows():
        row_num = idx + 2  # Account for header and 0-index
        for col in required_cols:
            if pd.isna(row[col]) or str(row[col]).strip() == "":
                result.add_warning(row_num, col, "EMPTY_FIELD", f"Required field '{col}' is empty")

    return result
```

## Error Message Examples

### Bad (unhelpful)
```
Error: invalid data
Error: check your CSV
Error: date wrong on line 15
```

### Good (actionable)
```
[Row 15:date] INVALID_DATE - Expected date format (YYYY-MM-DD, MM/DD/YYYY), got 'next tuesday'
MISSING_COLUMN - Required column 'status' not found. Available columns: id, date, address, desc
[Row 8:address] EMPTY_FIELD - Required field 'address' is empty
```

## Integration Pattern

Every command should call validation first:

```python
def clean_command(input_csv: Path, ...) -> None:
    result = validate_csv(input_csv, date_col=date_col, ...)
    if not result.is_valid:
        for err in result.errors:
            logger.error(format_error(err))
        raise SystemExit(1)
    # Proceed with cleaning...
```
