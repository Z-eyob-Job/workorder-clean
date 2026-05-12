"""Data models for workorder-clean."""

from dataclasses import dataclass, field
from enum import Enum


class Status(Enum):
    """Normalized work order status values."""

    COMPLETED = "COMPLETED"
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    CANCELLED = "CANCELLED"
    UNKNOWN = "UNKNOWN"


class Category(Enum):
    """Work order category values."""

    PLUMBING = "PLUMBING"
    ELECTRICAL = "ELECTRICAL"
    HVAC = "HVAC"
    APPLIANCE = "APPLIANCE"
    STRUCTURAL = "STRUCTURAL"
    GENERAL = "GENERAL"


@dataclass
class ValidationError:
    """Represents a single validation error or warning.

    Attributes:
        row: Row number (1-indexed, None for file-level errors)
        column: Column name (None for file-level errors)
        code: Error code (e.g., "MISSING_COLUMN", "INVALID_DATE")
        message: Human-readable error message
    """

    row: int | None
    column: str | None
    code: str
    message: str

    def format(self) -> str:
        """Format the error for display.

        Returns:
            Formatted error string following the pattern:
            [Row N:col] CODE - message
        """
        if self.row is not None and self.column is not None:
            return f"[Row {self.row}:{self.column}] {self.code} - {self.message}"
        elif self.column is not None:
            return f"[{self.column}] {self.code} - {self.message}"
        else:
            return f"{self.code} - {self.message}"


@dataclass
class ValidationResult:
    """Result of CSV validation.

    Attributes:
        is_valid: True if no errors (warnings allowed)
        errors: List of critical errors that block processing
        warnings: List of non-critical issues
        rows_checked: Number of data rows validated
    """

    is_valid: bool = True
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)
    rows_checked: int = 0

    def add_error(
        self, row: int | None, column: str | None, code: str, message: str
    ) -> None:
        """Add an error and mark result as invalid.

        Args:
            row: Row number (None for file-level errors)
            column: Column name (None for file-level errors)
            code: Error code
            message: Human-readable message
        """
        self.errors.append(ValidationError(row, column, code, message))
        self.is_valid = False

    def add_warning(
        self, row: int | None, column: str | None, code: str, message: str
    ) -> None:
        """Add a warning without affecting validity.

        Args:
            row: Row number (None for file-level errors)
            column: Column name (None for file-level errors)
            code: Warning code
            message: Human-readable message
        """
        self.warnings.append(ValidationError(row, column, code, message))

    def has_warnings(self) -> bool:
        """Check if there are any warnings.

        Returns:
            True if warnings exist
        """
        return len(self.warnings) > 0


@dataclass
class ColumnMapping:
    """Maps user-specified column names to expected columns.

    Attributes:
        date_col: Column name for date field
        address_col: Column name for address field
        status_col: Column name for status field
        description_col: Column name for description field
    """

    date_col: str = "date"
    address_col: str = "address"
    status_col: str = "status"
    description_col: str = "description"

    def required_columns(self) -> set[str]:
        """Get the set of required column names.

        Returns:
            Set of column names that must be present
        """
        return {self.date_col, self.address_col, self.status_col, self.description_col}
