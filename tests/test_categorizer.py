"""Tests for workorder_clean.categorizer module."""

import pytest

from workorder_clean.categorizer import categorize_description


class TestCategorizeDescription:
    """Tests for categorize_description function - FR-5 acceptance criteria."""

    @pytest.mark.parametrize(
        "description,expected",
        [
            # AC-5.1: PLUMBING
            ("Kitchen faucet leaking", "PLUMBING"),
            ("Toilet won't flush", "PLUMBING"),
            ("Drain is clogged", "PLUMBING"),
            ("Pipe burst in basement", "PLUMBING"),
            ("Water heater not working", "PLUMBING"),
            ("plumbing issue", "PLUMBING"),
            # AC-5.2: ELECTRICAL
            ("Outlet not working", "ELECTRICAL"),
            ("Light switch broken", "ELECTRICAL"),
            ("Wire exposed in wall", "ELECTRICAL"),
            ("Breaker keeps tripping", "ELECTRICAL"),
            ("Electric problem", "ELECTRICAL"),
            ("No power in bedroom", "ELECTRICAL"),
            # AC-5.3: HVAC
            ("No heat in unit", "HVAC"),
            ("AC not cooling", "HVAC"),
            ("Air conditioning broken", "HVAC"),
            ("Furnace won't ignite", "HVAC"),
            ("Thermostat not working", "HVAC"),
            ("HVAC maintenance", "HVAC"),
            ("Vent blocked", "HVAC"),
            # AC-5.4: APPLIANCE
            ("Refrigerator not cold", "APPLIANCE"),
            ("Stove burner broken", "APPLIANCE"),
            ("Oven not heating", "APPLIANCE"),
            ("Dishwasher leaking", "APPLIANCE"),
            ("Washer won't spin", "APPLIANCE"),
            ("Dryer not drying", "APPLIANCE"),
            ("Microwave sparking", "APPLIANCE"),
            # AC-5.5: STRUCTURAL
            ("Door won't close", "STRUCTURAL"),
            ("Window cracked", "STRUCTURAL"),
            ("Roof leaking", "STRUCTURAL"),
            ("Floor squeaky", "STRUCTURAL"),
            ("Wall has hole", "STRUCTURAL"),
            ("Ceiling damaged", "STRUCTURAL"),
            ("Foundation crack", "STRUCTURAL"),
            # AC-5.6: GENERAL (no keywords match)
            ("General maintenance needed", "GENERAL"),
            ("Inspection required", "GENERAL"),
            ("Paint touch up", "GENERAL"),
        ],
    )
    def test_categorization(self, description: str, expected: str) -> None:
        """Test keyword-based categorization."""
        assert categorize_description(description) == expected

    def test_case_insensitive(self) -> None:
        """AC-5.8: Keyword matching is case-insensitive."""
        assert categorize_description("LEAK in kitchen") == "PLUMBING"
        assert categorize_description("OUTLET broken") == "ELECTRICAL"

    def test_word_boundary_matching(self) -> None:
        """AC-5.9: Keywords match whole words only."""
        # "power" should not match "powerpoint"
        assert categorize_description("powerpoint presentation") == "GENERAL"
        # "power" should match as whole word
        assert categorize_description("no power in unit") == "ELECTRICAL"

    def test_empty_description(self) -> None:
        """AC-5.10: Empty descriptions categorized as GENERAL."""
        assert categorize_description("") == "GENERAL"
        assert categorize_description("   ") == "GENERAL"

    def test_priority_order(self) -> None:
        """AC-5.7: First matching category wins (priority order)."""
        # "leak" matches PLUMBING, "light" matches ELECTRICAL
        # PLUMBING should win as it comes first in category order
        assert categorize_description("light fixture has a leak") == "PLUMBING"
