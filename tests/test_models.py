"""Tests for workorder_clean.models."""

import pytest

from workorder_clean.models import (
    Category,
    ColumnMapping,
    Status,
    ValidationError,
    ValidationResult,
)


class TestValidationError:
    """Tests for ValidationError dataclass."""

    def test_format_with_row_and_column(self) -> None:
        """Error with row and column formats correctly."""
        error = ValidationError(
            row=15, column="date", code="INVALID_DATE", message="Could not parse date"
        )
        assert error.format() == "[Row 15:date] INVALID_DATE - Could not parse date"

    def test_format_with_column_only(self) -> None:
        """Error with column but no row formats correctly."""
        error = ValidationError(
            row=None,
            column="status",
            code="MISSING_COLUMN",
            message="Required column 'status' not found",
        )
        assert (
            error.format()
            == "[status] MISSING_COLUMN - Required column 'status' not found"
        )

    def test_format_file_level_error(self) -> None:
        """File-level error (no row or column) formats correctly."""
        error = ValidationError(
            row=None,
            column=None,
            code="FILE_NOT_FOUND",
            message="File 'test.csv' does not exist",
        )
        assert error.format() == "FILE_NOT_FOUND - File 'test.csv' does not exist"


class TestValidationResult:
    """Tests for ValidationResult dataclass."""

    def test_default_is_valid(self) -> None:
        """New ValidationResult is valid by default."""
        result = ValidationResult()
        assert result.is_valid is True
        assert result.errors == []
        assert result.warnings == []
        assert result.rows_checked == 0

    def test_add_error_makes_invalid(self) -> None:
        """Adding an error marks result as invalid."""
        result = ValidationResult()
        result.add_error(None, None, "FILE_NOT_FOUND", "File not found")

        assert result.is_valid is False
        assert len(result.errors) == 1
        assert result.errors[0].code == "FILE_NOT_FOUND"

    def test_add_warning_keeps_valid(self) -> None:
        """Adding a warning does not affect validity."""
        result = ValidationResult()
        result.add_warning(5, "date", "EMPTY_FIELD", "Field is empty")

        assert result.is_valid is True
        assert len(result.warnings) == 1
        assert result.warnings[0].code == "EMPTY_FIELD"

    def test_has_warnings(self) -> None:
        """has_warnings returns correct boolean."""
        result = ValidationResult()
        assert result.has_warnings() is False

        result.add_warning(1, "col", "CODE", "msg")
        assert result.has_warnings() is True

    def test_multiple_errors_and_warnings(self) -> None:
        """Can accumulate multiple errors and warnings."""
        result = ValidationResult()
        result.add_error(None, "col1", "ERR1", "Error 1")
        result.add_error(None, "col2", "ERR2", "Error 2")
        result.add_warning(1, "col3", "WARN1", "Warning 1")

        assert result.is_valid is False
        assert len(result.errors) == 2
        assert len(result.warnings) == 1


class TestColumnMapping:
    """Tests for ColumnMapping dataclass."""

    def test_default_column_names(self) -> None:
        """Default column names are set correctly."""
        mapping = ColumnMapping()
        assert mapping.date_col == "date"
        assert mapping.address_col == "address"
        assert mapping.status_col == "status"
        assert mapping.description_col == "description"

    def test_custom_column_names(self) -> None:
        """Custom column names can be set."""
        mapping = ColumnMapping(
            date_col="Work Date",
            address_col="Property Address",
            status_col="Status Code",
            description_col="Issue Description",
        )
        assert mapping.date_col == "Work Date"
        assert mapping.address_col == "Property Address"

    def test_required_columns(self) -> None:
        """required_columns returns set of all column names."""
        mapping = ColumnMapping(date_col="dt", address_col="addr")
        required = mapping.required_columns()

        assert required == {"dt", "addr", "status", "description"}


class TestEnums:
    """Tests for Status and Category enums."""

    def test_status_values(self) -> None:
        """Status enum has expected values."""
        assert Status.COMPLETED.value == "COMPLETED"
        assert Status.OPEN.value == "OPEN"
        assert Status.IN_PROGRESS.value == "IN_PROGRESS"
        assert Status.CANCELLED.value == "CANCELLED"
        assert Status.UNKNOWN.value == "UNKNOWN"

    def test_category_values(self) -> None:
        """Category enum has expected values."""
        assert Category.PLUMBING.value == "PLUMBING"
        assert Category.ELECTRICAL.value == "ELECTRICAL"
        assert Category.HVAC.value == "HVAC"
        assert Category.APPLIANCE.value == "APPLIANCE"
        assert Category.STRUCTURAL.value == "STRUCTURAL"
        assert Category.GENERAL.value == "GENERAL"
