"""Tests for workorder_clean.cleaner module."""

import pytest

from workorder_clean.cleaner import normalize_address, normalize_date, normalize_status


class TestNormalizeDate:
    """Tests for normalize_date function - FR-2 acceptance criteria."""

    @pytest.mark.parametrize(
        "input_date,expected",
        [
            # AC-2.1: MM/DD/YYYY to YYYY-MM-DD
            ("3/15/2024", "2024-03-15"),
            ("03/15/2024", "2024-03-15"),
            ("12/31/2024", "2024-12-31"),
            # AC-2.1: Ambiguous dates use US format (month first)
            ("01/02/2024", "2024-01-02"),  # January 2nd, not February 1st
            # AC-2.3: Natural language dates
            ("March 5, 2024", "2024-03-05"),
            ("January 15, 2024", "2024-01-15"),
            # AC-2.4: Ordinal dates
            ("5th March 2024", "2024-03-05"),
            ("1st January 2024", "2024-01-01"),
            ("22nd December 2024", "2024-12-22"),
            # AC-2.5: Already valid ISO 8601
            ("2024-03-15", "2024-03-15"),
            ("2024-01-01", "2024-01-01"),
            # AC-2.6: Invalid dates
            ("invalid date", "INVALID_DATE"),
            ("not a date", "INVALID_DATE"),
            ("", "INVALID_DATE"),
            # AC-2.8: Invalid calendar dates
            ("2024-02-30", "INVALID_DATE"),
            ("2024-13-01", "INVALID_DATE"),
        ],
    )
    def test_date_normalization(self, input_date: str, expected: str) -> None:
        """Test various date format normalizations."""
        assert normalize_date(input_date) == expected

    def test_whitespace_handling(self) -> None:
        """Handles leading/trailing whitespace."""
        assert normalize_date("  3/15/2024  ") == "2024-03-15"


class TestNormalizeAddress:
    """Tests for normalize_address function - FR-3 acceptance criteria."""

    def test_title_case(self) -> None:
        """AC-3.1: Capitalizes first letter of each word."""
        assert normalize_address("123 main street") == "123 Main St"

    @pytest.mark.parametrize(
        "input_addr,expected",
        [
            # AC-3.2: Street normalization
            ("123 Main Street", "123 Main St"),
            ("123 Main St.", "123 Main St"),
            # AC-3.3: Avenue normalization
            ("456 Oak Avenue", "456 Oak Ave"),
            ("456 Oak Ave.", "456 Oak Ave"),
            # AC-3.4: Road normalization
            ("789 Elm Road", "789 Elm Rd"),
            # AC-3.5: Drive normalization
            ("100 Pine Drive", "100 Pine Dr"),
        ],
    )
    def test_street_suffix_normalization(self, input_addr: str, expected: str) -> None:
        """Test street suffix normalizations."""
        assert normalize_address(input_addr) == expected

    @pytest.mark.parametrize(
        "input_addr,expected",
        [
            # AC-3.6: Unit designator normalization
            ("123 Main St Apartment 4", "123 Main St Apt 4"),
            ("123 Main St Unit 4", "123 Main St Apt 4"),
            ("123 Main St #4", "123 Main St Apt 4"),
            ("123 Main St Apt. 4", "123 Main St Apt 4"),
        ],
    )
    def test_unit_normalization(self, input_addr: str, expected: str) -> None:
        """Test unit designator normalizations."""
        assert normalize_address(input_addr) == expected

    def test_whitespace_trimming(self) -> None:
        """AC-3.7: Trims leading/trailing whitespace."""
        assert normalize_address("  123 Main St  ") == "123 Main St"

    def test_collapse_spaces(self) -> None:
        """AC-3.8: Collapses multiple spaces."""
        assert normalize_address("123  Main   St") == "123 Main St"

    @pytest.mark.parametrize(
        "input_addr,expected",
        [
            # AC-3.9: Compass directions preserved uppercase
            ("123 Main St NW", "123 Main St NW"),
            ("456 Oak Ave SE", "456 Oak Ave SE"),
            ("789 Elm Rd N", "789 Elm Rd N"),
        ],
    )
    def test_compass_directions(self, input_addr: str, expected: str) -> None:
        """Test compass direction preservation."""
        assert normalize_address(input_addr) == expected

    def test_po_box_normalization(self) -> None:
        """AC-3.10: PO Box normalization."""
        assert normalize_address("P.O. Box 123") == "PO Box 123"
        assert normalize_address("PO BOX 123") == "PO Box 123"
        assert normalize_address("post office box 123") == "PO Box 123"

    def test_truncation(self) -> None:
        """AC-3.11: Truncates at 500 characters."""
        long_addr = "123 Main St " * 100  # Much longer than 500 chars
        result = normalize_address(long_addr)
        assert len(result) == 500
        assert result.endswith("...")

    def test_empty_address(self) -> None:
        """Empty address returns empty string."""
        assert normalize_address("") == ""
        assert normalize_address("   ") == ""


class TestNormalizeStatus:
    """Tests for normalize_status function - FR-4 acceptance criteria."""

    @pytest.mark.parametrize(
        "input_status,expected",
        [
            # AC-4.1: COMPLETED mappings
            ("done", "COMPLETED"),
            ("Done", "COMPLETED"),
            ("DONE", "COMPLETED"),
            ("completed", "COMPLETED"),
            ("finished", "COMPLETED"),
            ("closed", "COMPLETED"),
            # AC-4.2: OPEN mappings
            ("open", "OPEN"),
            ("new", "OPEN"),
            ("pending", "OPEN"),
            ("submitted", "OPEN"),
            # AC-4.3: IN_PROGRESS mappings
            ("in progress", "IN_PROGRESS"),
            ("in-progress", "IN_PROGRESS"),
            ("working", "IN_PROGRESS"),
            ("assigned", "IN_PROGRESS"),
            # AC-4.4: CANCELLED mappings
            ("cancelled", "CANCELLED"),
            ("canceled", "CANCELLED"),
            ("void", "CANCELLED"),
            # AC-4.5: Unknown status
            ("unknown_status", "UNKNOWN"),
            ("random", "UNKNOWN"),
            ("", "UNKNOWN"),
        ],
    )
    def test_status_normalization(self, input_status: str, expected: str) -> None:
        """Test status value mappings."""
        assert normalize_status(input_status) == expected

    def test_whitespace_handling(self) -> None:
        """Handles whitespace in status."""
        assert normalize_status("  done  ") == "COMPLETED"
