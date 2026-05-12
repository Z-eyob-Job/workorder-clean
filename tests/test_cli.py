"""Tests for workorder_clean.cli module."""

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from workorder_clean.cli import main


FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def runner() -> CliRunner:
    """Create a CLI test runner."""
    return CliRunner()


class TestMainGroup:
    """Tests for main CLI group."""

    def test_version(self, runner: CliRunner) -> None:
        """--version shows version."""
        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_help(self, runner: CliRunner) -> None:
        """--help shows help text."""
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "Clean and normalize" in result.output
        assert "clean" in result.output
        assert "summary" in result.output
        assert "validate" in result.output


class TestCleanCommand:
    """Tests for clean command - FR-6 acceptance criteria."""

    def test_clean_valid_csv(self, runner: CliRunner, tmp_path: Path) -> None:
        """Clean command processes valid CSV."""
        input_file = FIXTURES_DIR / "valid_workorders.csv"
        output_file = tmp_path / "output.csv"

        result = runner.invoke(main, ["clean", str(input_file), "-o", str(output_file)])

        assert result.exit_code == 0
        assert output_file.exists()
        content = output_file.read_text()
        assert "category" in content  # AC-6.1

    def test_clean_file_not_found(self, runner: CliRunner) -> None:
        """Clean command exits 1 for missing file."""
        result = runner.invoke(main, ["clean", "/nonexistent/file.csv"])
        assert result.exit_code == 1
        assert "FILE_NOT_FOUND" in result.output

    def test_clean_default_output_name(self, runner: CliRunner, tmp_path: Path) -> None:
        """AC-6.3: Default output is cleaned_<input>.csv."""
        # Create a test file in tmp_path
        input_file = tmp_path / "test.csv"
        input_file.write_text("id,date,address,status,description\n1,2024-01-01,123 Main St,open,test\n")

        result = runner.invoke(main, ["clean", str(input_file)], catch_exceptions=False)

        assert result.exit_code == 0
        expected_output = tmp_path / "cleaned_test.csv"
        assert expected_output.exists()

    def test_clean_force_overwrite(self, runner: CliRunner, tmp_path: Path) -> None:
        """AC-6.4: --force overwrites existing file."""
        input_file = FIXTURES_DIR / "valid_workorders.csv"
        output_file = tmp_path / "output.csv"
        output_file.write_text("existing content")

        result = runner.invoke(
            main, ["clean", str(input_file), "-o", str(output_file), "--force"]
        )

        assert result.exit_code == 0
        assert "existing content" not in output_file.read_text()

    def test_clean_no_force_exits(self, runner: CliRunner, tmp_path: Path) -> None:
        """AC-6.5: Exits 1 if file exists without --force."""
        input_file = FIXTURES_DIR / "valid_workorders.csv"
        output_file = tmp_path / "output.csv"
        output_file.write_text("existing content")

        result = runner.invoke(
            main, ["clean", str(input_file), "-o", str(output_file)]
        )

        assert result.exit_code == 1

    def test_clean_help(self, runner: CliRunner) -> None:
        """Clean command has help text."""
        result = runner.invoke(main, ["clean", "--help"])
        assert result.exit_code == 0
        assert "Clean and normalize" in result.output


class TestSummaryCommand:
    """Tests for summary command - FR-7 acceptance criteria."""

    def test_summary_text_format(self, runner: CliRunner) -> None:
        """AC-7.7: Text format output."""
        input_file = FIXTURES_DIR / "valid_workorders.csv"

        result = runner.invoke(main, ["summary", str(input_file)])

        assert result.exit_code == 0
        assert "Work Order Summary Report" in result.output
        assert "Total Work Orders:" in result.output
        assert "By Status:" in result.output
        assert "By Category:" in result.output

    def test_summary_json_format(self, runner: CliRunner) -> None:
        """AC-7.7: JSON format output."""
        input_file = FIXTURES_DIR / "valid_workorders.csv"

        result = runner.invoke(main, ["summary", str(input_file), "--format", "json"])

        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "total" in data
        assert "by_status" in data
        assert "by_category" in data

    def test_summary_csv_format(self, runner: CliRunner) -> None:
        """AC-7.7: CSV format output."""
        input_file = FIXTURES_DIR / "valid_workorders.csv"

        result = runner.invoke(main, ["summary", str(input_file), "--format", "csv"])

        assert result.exit_code == 0
        assert "metric,category,count" in result.output

    def test_summary_to_file(self, runner: CliRunner, tmp_path: Path) -> None:
        """AC-7.6: Output to file."""
        input_file = FIXTURES_DIR / "valid_workorders.csv"
        output_file = tmp_path / "report.txt"

        result = runner.invoke(
            main, ["summary", str(input_file), "-o", str(output_file)]
        )

        assert result.exit_code == 0
        assert output_file.exists()
        assert "Work Order Summary Report" in output_file.read_text()

    def test_summary_help(self, runner: CliRunner) -> None:
        """Summary command has help text."""
        result = runner.invoke(main, ["summary", "--help"])
        assert result.exit_code == 0
        assert "Generate a summary report" in result.output


class TestValidateCommand:
    """Tests for validate command - FR-8 acceptance criteria."""

    def test_validate_valid_csv(self, runner: CliRunner) -> None:
        """AC-8.5: Exit 0 for valid CSV."""
        input_file = FIXTURES_DIR / "valid_workorders.csv"

        result = runner.invoke(main, ["validate", str(input_file)])

        assert result.exit_code == 0
        assert "Validation PASSED" in result.output

    def test_validate_missing_columns(self, runner: CliRunner) -> None:
        """AC-8.2, AC-8.6: Exit 1 for missing columns."""
        input_file = FIXTURES_DIR / "missing_columns.csv"

        result = runner.invoke(main, ["validate", str(input_file)])

        assert result.exit_code == 1
        assert "Validation FAILED" in result.output
        assert "MISSING_COLUMN" in result.output

    def test_validate_with_warnings(self, runner: CliRunner) -> None:
        """AC-8.3, AC-8.4: Reports warnings but passes."""
        input_file = FIXTURES_DIR / "empty_fields.csv"

        result = runner.invoke(main, ["validate", str(input_file)])

        assert result.exit_code == 0
        assert "Validation PASSED" in result.output
        assert "Warnings:" in result.output

    def test_validate_strict_mode(self, runner: CliRunner) -> None:
        """AC-8.7: --strict treats warnings as errors."""
        input_file = FIXTURES_DIR / "empty_fields.csv"

        result = runner.invoke(main, ["validate", str(input_file), "--strict"])

        assert result.exit_code == 1
        assert "Validation FAILED" in result.output

    def test_validate_help(self, runner: CliRunner) -> None:
        """Validate command has help text."""
        result = runner.invoke(main, ["validate", "--help"])
        assert result.exit_code == 0
        assert "Validate CSV structure" in result.output


class TestColumnMapping:
    """Tests for column mapping options - FR-9."""

    def test_custom_column_names(self, runner: CliRunner, tmp_path: Path) -> None:
        """AC-9.1 to AC-9.4: Custom column mapping works."""
        # Create CSV with custom column names
        input_file = tmp_path / "custom.csv"
        input_file.write_text(
            "id,work_date,property,state,notes\n"
            "1,2024-01-15,123 Main St,open,Fix leak\n"
        )
        output_file = tmp_path / "output.csv"

        result = runner.invoke(
            main,
            [
                "clean",
                str(input_file),
                "-o",
                str(output_file),
                "--date-col",
                "work_date",
                "--address-col",
                "property",
                "--status-col",
                "state",
                "--description-col",
                "notes",
            ],
        )

        assert result.exit_code == 0
        assert output_file.exists()
