"""Work order categorization module for workorder-clean.

Categorizes work orders based on description keywords per FR-5.
"""

import re

from workorder_clean.models import Category


# Keywords for each category, in priority order per AC-5.7
# Keywords match as whole words only per AC-5.9
CATEGORY_KEYWORDS: list[tuple[Category, list[str]]] = [
    # AC-5.1: PLUMBING
    (
        Category.PLUMBING,
        ["leak", "faucet", "toilet", "drain", "pipe", "water heater", "plumb", "plumbing"],
    ),
    # AC-5.2: ELECTRICAL
    (
        Category.ELECTRICAL,
        ["outlet", "switch", "light", "wire", "breaker", "electric", "power"],
    ),
    # AC-5.3: HVAC
    (
        Category.HVAC,
        ["heat", "ac", "air condition", "conditioning", "furnace", "thermostat", "hvac", "vent"],
    ),
    # AC-5.4: APPLIANCE
    (
        Category.APPLIANCE,
        [
            "refrigerator",
            "stove",
            "oven",
            "dishwasher",
            "washer",
            "dryer",
            "microwave",
        ],
    ),
    # AC-5.5: STRUCTURAL
    (
        Category.STRUCTURAL,
        ["door", "window", "roof", "floor", "wall", "ceiling", "foundation"],
    ),
]


def categorize_description(description: str) -> str:
    """Categorize a work order based on its description.

    Per FR-5:
    - Case-insensitive matching (AC-5.8)
    - Word boundary matching only (AC-5.9)
    - First matching category wins (AC-5.7 priority order)
    - Empty descriptions categorized as GENERAL (AC-5.10)

    Args:
        description: Work order description text

    Returns:
        Category string (PLUMBING, ELECTRICAL, HVAC, APPLIANCE, STRUCTURAL, or GENERAL)
    """
    # AC-5.10: Empty or whitespace-only descriptions
    if not description or not str(description).strip():
        return Category.GENERAL.value

    desc_lower = str(description).lower()

    # Check categories in priority order (AC-5.7)
    for category, keywords in CATEGORY_KEYWORDS:
        for keyword in keywords:
            # AC-5.9: Word boundary matching
            pattern = rf"\b{re.escape(keyword)}\b"
            if re.search(pattern, desc_lower):
                return category.value

    # AC-5.6: Default to GENERAL
    return Category.GENERAL.value
