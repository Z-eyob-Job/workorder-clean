"""Data cleaning and normalization module for workorder-clean.

Handles date, address, and status normalization per FR-2, FR-3, FR-4.
"""

import re
from datetime import datetime

from dateutil import parser as date_parser


# Status mappings per FR-4
STATUS_MAPPINGS: dict[str, str] = {
    # COMPLETED mappings (AC-4.1)
    "done": "COMPLETED",
    "completed": "COMPLETED",
    "finished": "COMPLETED",
    "closed": "COMPLETED",
    # OPEN mappings (AC-4.2)
    "open": "OPEN",
    "new": "OPEN",
    "pending": "OPEN",
    "submitted": "OPEN",
    # IN_PROGRESS mappings (AC-4.3)
    "in progress": "IN_PROGRESS",
    "in-progress": "IN_PROGRESS",
    "working": "IN_PROGRESS",
    "assigned": "IN_PROGRESS",
    # CANCELLED mappings (AC-4.4)
    "cancelled": "CANCELLED",
    "canceled": "CANCELLED",
    "void": "CANCELLED",
}

# Street suffix normalizations per FR-3
# Order matters: check longer patterns first
STREET_SUFFIX_PATTERNS: list[tuple[str, str]] = [
    (r"\bstreet\b", "St"),
    (r"\bst\.", "St"),
    (r"\bavenue\b", "Ave"),
    (r"\bave\.", "Ave"),
    (r"\broad\b", "Rd"),
    (r"\brd\.", "Rd"),
    (r"\bdrive\b", "Dr"),
    (r"\bdr\.", "Dr"),
    (r"\blane\b", "Ln"),
    (r"\bln\.", "Ln"),
    (r"\bboulevard\b", "Blvd"),
    (r"\bblvd\.", "Blvd"),
    (r"\bcourt\b", "Ct"),
    (r"\bct\.", "Ct"),
    (r"\bcircle\b", "Cir"),
    (r"\bcir\.", "Cir"),
    (r"\bplace\b", "Pl"),
    (r"\bpl\.", "Pl"),
]

# Unit designator normalizations per AC-3.6
# Note: These are applied AFTER title case, so match title case versions
UNIT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bApartment\b"), "Apt"),
    (re.compile(r"\bApt\.\s*"), "Apt "),
    (re.compile(r"\bUnit\s*#?"), "Apt "),  # "Unit #12" or "Unit 12" -> "Apt 12"
    (re.compile(r"(?<!\bApt\s)#(\d)"), r"Apt \1"),  # "#12" -> "Apt 12" (only if not preceded by Apt)
]

# Compass directions to preserve uppercase per AC-3.9
COMPASS_DIRECTIONS = {"N", "S", "E", "W", "NE", "NW", "SE", "SW"}

# PO Box patterns per AC-3.10
PO_BOX_PATTERN = re.compile(
    r"\b(p\.?\s*o\.?\s*box|post\s+office\s+box)\b", re.IGNORECASE
)


def normalize_date(date_str: str) -> str:
    """Normalize a date string to ISO 8601 format (YYYY-MM-DD).

    Handles various formats per FR-2:
    - MM/DD/YYYY (AC-2.1, US format assumed for ambiguous dates)
    - DD-MM-YYYY (AC-2.2, only when day > 12)
    - Natural language like "March 5, 2024" (AC-2.3)
    - Ordinal dates like "5th March 2024" (AC-2.4)
    - Already valid ISO 8601 dates (AC-2.5)
    - Dates without year assume current year (AC-2.7)

    Args:
        date_str: Raw date string to normalize

    Returns:
        ISO 8601 date string (YYYY-MM-DD) or "INVALID_DATE" if unparseable (AC-2.6)
    """
    if not date_str or not str(date_str).strip():
        return "INVALID_DATE"

    date_str = str(date_str).strip()

    # Check if already valid ISO 8601
    iso_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    if iso_pattern.match(date_str):
        try:
            parsed = datetime.strptime(date_str, "%Y-%m-%d")
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            return "INVALID_DATE"

    # Remove ordinal suffixes (1st, 2nd, 3rd, 4th, etc.)
    date_str = re.sub(r"(\d+)(st|nd|rd|th)\b", r"\1", date_str, flags=re.IGNORECASE)

    try:
        # Use dateutil parser with dayfirst=False for US format (AC-2.1)
        parsed = date_parser.parse(date_str, dayfirst=False, fuzzy=True)

        # Validate the parsed date is reasonable (AC-2.8)
        if parsed.year < 1900 or parsed.year > 2100:
            return "INVALID_DATE"

        return parsed.strftime("%Y-%m-%d")

    except (ValueError, TypeError, date_parser.ParserError):
        return "INVALID_DATE"


def normalize_address(address: str) -> str:
    """Normalize an address string to consistent format.

    Per FR-3:
    - Title case (AC-3.1)
    - Normalize street suffixes (AC-3.2 to AC-3.5)
    - Normalize unit designators to "Apt" (AC-3.6)
    - Trim whitespace (AC-3.7)
    - Collapse multiple spaces (AC-3.8)
    - Preserve compass directions uppercase (AC-3.9)
    - Normalize PO Box (AC-3.10)
    - Truncate at 500 chars (AC-3.11)

    Args:
        address: Raw address string

    Returns:
        Normalized address string
    """
    if not address or not str(address).strip():
        return ""

    addr = str(address).strip()

    # AC-3.8: Collapse multiple spaces
    addr = re.sub(r"\s+", " ", addr)

    # AC-3.1: Title case
    addr = addr.title()

    # AC-3.9: Restore compass directions to uppercase
    words = addr.split()
    for i, word in enumerate(words):
        if word.upper() in COMPASS_DIRECTIONS:
            words[i] = word.upper()
    addr = " ".join(words)

    # AC-3.10: Normalize PO Box (after title case, so we can fix it)
    addr = PO_BOX_PATTERN.sub("PO Box", addr)

    # Normalize street suffixes (AC-3.2 to AC-3.5)
    for pattern_str, normalized in STREET_SUFFIX_PATTERNS:
        pattern = re.compile(pattern_str, re.IGNORECASE)
        addr = pattern.sub(normalized, addr)

    # AC-3.6: Normalize unit designators
    for pattern, replacement in UNIT_PATTERNS:
        addr = pattern.sub(replacement, addr)

    # Clean up any double spaces created
    addr = re.sub(r"\s+", " ", addr).strip()

    # AC-3.11: Truncate at 500 characters
    if len(addr) > 500:
        addr = addr[:497] + "..."

    return addr


def normalize_status(status: str) -> str:
    """Normalize a status string to standard values.

    Per FR-4, maps various status strings (case-insensitive) to:
    - COMPLETED (AC-4.1)
    - OPEN (AC-4.2)
    - IN_PROGRESS (AC-4.3)
    - CANCELLED (AC-4.4)
    - UNKNOWN (AC-4.5) for unrecognized values

    Args:
        status: Raw status string

    Returns:
        Normalized status string
    """
    if not status or not str(status).strip():
        return "UNKNOWN"

    status_lower = str(status).strip().lower()

    return STATUS_MAPPINGS.get(status_lower, "UNKNOWN")
