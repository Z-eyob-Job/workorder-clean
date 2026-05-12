"""Tests for workorder_clean.reader module."""

from pathlib import Path

import pytest

from workorder_clean.models import ColumnMapping
from workorder_clean.reader import check_empty_fields, read_csv


FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestReadCsv:
    """Tests for read_csv function - FR-1 acceptance criteria."""

    def test_read_valid_csv(self) -> None:
        """AC-1.1: Accepts CSV files with headers."""
        file_path = FIXTURES_DIR / "valid_workorders.csv"
        df, result = read_csv(file_path)

        assert result.is_valid is True
        assert df is not None
        assert len(df) == 2
        assert result.rows_checked == 2
        assert "date" in df.columns
        assert "address" in df.columns

    def test_file_not_found(self) -> None:
        """AC-1.4: Exits with error if file not found."""
        file_path = Path("/nonexistent/file.csv")
        df, result = read_csv(file_path)

        assert result.is_valid is False
        assert df is None
        assert len(result.errors) == 1
        assert result.errors[0].code == "FILE_NOT_FOUND"
        assert "does not exist" in result.errors[0].message

    def test_invalid_encoding(self) -> None:
        """AC-1.2: Rejects non-UTF-8 with error message."""
        file_path = FIXTURES_DIR / "invalid_encoding.csv"
        df, result = read_csv(file_path)

        assert result.is_valid is False
        assert df is None
        assert len(result.errors) == 1
        assert result.errors[0].code == "ENCODING_ERROR"
        assert "UTF-8" in result.errors[0].message

    def test_empty_csv_headers_only(self) -> None:
        """AC-1.6: Handles empty CSV (headers only) gracefully."""
        file_path = FIXTURES_DIR / "empty_workorders.csv"
        df, result = read_csv(file_path)

        assert result.is_valid is True
        assert df is not None
        assert len(df) == 0
        assert result.rows_checked == 0

    def test_duplicate_headers(self) -> None:
        """AC-1.8: Exits with error if duplicate column headers detected."""
        file_path = FIXTURES_DIR / "duplicate_headers.csv"
        df, result = read_csv(file_path)

        assert result.is_valid is False
        assert df is None
        assert len(result.errors) == 1
        assert result.errors[0].code == "DUPLICATE_COLUMNS"
        assert "'date'" in result.errors[0].message

    def test_missing_required_columns(self) -> None:
        """AC-1.5 / FR-8: Reports missing required columns."""
        file_path = FIXTURES_DIR / "missing_columns.csv"
        df, result = read_csv(file_path)

        assert result.is_valid is False
        assert df is None
        # Missing: status, description
        assert len(result.errors) == 2
        codes = {e.code for e in result.errors}
        assert codes == {"MISSING_COLUMN"}
        columns = {e.column for e in result.errors}
        assert "status" in columns
        assert "description" in columns

    def test_quoted_fields_rfc4180(self) -> None:
        """AC-1.7: Handles quoted fields with commas and newlines."""
        file_path = FIXTURES_DIR / "quoted_fields.csv"
        df, result = read_csv(file_path)

        assert result.is_valid is True
        assert df is not None
        assert len(df) == 2
        # Check that comma in address is preserved
        assert "Apt 4" in df.iloc[0]["address"]
        # Check that newline in description is preserved
        assert "replacement" in df.iloc[1]["description"]

    def test_custom_column_mapping(self) -> None:
        """AC-9.1-9.5: Custom column mapping works."""
        # Create a temporary test file with custom column names
        import tempfile
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False
        ) as f:
            f.write("id,work_date,property,state,notes\n")
            f.write("1,2024-01-15,123 Main St,open,Fix leak\n")
            temp_path = Path(f.name)

        try:
            mapping = ColumnMapping(
                date_col="work_date",
                address_col="property",
                status_col="state",
                description_col="notes",
            )
            df, result = read_csv(temp_path, column_mapping=mapping)

            assert result.is_valid is True
            assert df is not None
        finally:
            temp_path.unlink()

    def test_many_columns(self) -> None:
        """AC-1.3: Handles files with up to 50 columns."""
        import tempfile
        # Create CSV with 50 columns including required ones
        cols = ["date", "address", "status", "description"] + [
            f"col{i}" for i in range(46)
        ]
        header = ",".join(cols)
        row = "2024-01-15,123 Main St,open,Fix leak" + ",val" * 46

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False
        ) as f:
            f.write(header + "\n")
            f.write(row + "\n")
            temp_path = Path(f.name)

        try:
            df, result = read_csv(temp_path)
            assert result.is_valid is True
            assert df is not None
            assert len(df.columns) == 50
        finally:
            temp_path.unlink()


class TestCheckEmptyFields:
    """Tests for check_empty_fields function."""

    def test_detects_empty_fields(self) -> None:
        """Adds warnings for empty required fields."""
        file_path = FIXTURES_DIR / "empty_fields.csv"
        mapping = ColumnMapping()
        df, result = read_csv(file_path, mapping)

        assert df is not None
        check_empty_fields(df, mapping, result)

        # Row 2 has empty date, Row 3 has empty address and description
        assert len(result.warnings) == 3
        assert result.is_valid is True  # Warnings don't affect validity

        # Check warning details
        warning_cols = {w.column for w in result.warnings}
        assert "date" in warning_cols
        assert "address" in warning_cols
        assert "description" in warning_cols

    def test_no_warnings_for_valid_data(self) -> None:
        """No warnings when all required fields are filled."""
        file_path = FIXTURES_DIR / "valid_workorders.csv"
        mapping = ColumnMapping()
        df, result = read_csv(file_path, mapping)

        assert df is not None
        check_empty_fields(df, mapping, result)

        assert len(result.warnings) == 0

    def test_warning_row_numbers_correct(self) -> None:
        """Warning row numbers are 1-indexed accounting for header."""
        file_path = FIXTURES_DIR / "empty_fields.csv"
        mapping = ColumnMapping()
        df, result = read_csv(file_path, mapping)

        assert df is not None
        check_empty_fields(df, mapping, result)

        # Row 2 in file (index 1) should be row number 3 (header=1, first data=2)
        # Actually: header is row 1, data row 0 is row 2, data row 1 is row 3
        row_nums = {w.row for w in result.warnings}
        assert 3 in row_nums  # Second data row (empty date)
        assert 4 in row_nums  # Third data row (empty address, description)
