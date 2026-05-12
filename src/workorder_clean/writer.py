"""CSV output module for workorder-clean.

Handles writing cleaned CSV files per FR-6.
"""

import logging
import sys
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def write_csv(
    df: pd.DataFrame,
    output_path: Path,
    force: bool = False,
) -> bool:
    """Write DataFrame to CSV file.

    Per FR-6:
    - Writes UTF-8 with LF line endings (AC-6.8)
    - Checks if file exists and --force flag (AC-6.4, AC-6.5)
    - Prints row count to stderr on success (AC-6.6)

    Args:
        df: DataFrame to write
        output_path: Path to output file
        force: If True, overwrite existing file

    Returns:
        True if successful, False otherwise

    Raises:
        SystemExit: If file exists and force is False
    """
    # AC-6.5: Check if output exists
    if output_path.exists() and not force:
        logger.error(
            "Output file '%s' already exists. Use --force to overwrite.", output_path
        )
        return False

    try:
        # AC-6.8: UTF-8 encoding with LF line endings
        df.to_csv(output_path, index=False, encoding="utf-8", lineterminator="\n")

        # AC-6.6: Print row count to stderr
        print(f"Wrote {len(df)} rows to {output_path}", file=sys.stderr)
        logger.info("Wrote %d rows to %s", len(df), output_path)

        return True

    except PermissionError:
        logger.error("Permission denied writing to '%s'", output_path)
        return False
    except OSError as e:
        logger.error("Error writing to '%s': %s", output_path, e)
        return False


def get_default_output_path(input_path: Path) -> Path:
    """Generate default output path from input path.

    Per AC-6.3: Defaults to "cleaned_<input_filename>.csv"

    Args:
        input_path: Path to input file

    Returns:
        Default output path
    """
    return input_path.parent / f"cleaned_{input_path.name}"
