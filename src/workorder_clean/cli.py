"""CLI entry point for workorder-clean.

Implements clean, summary, and validate commands per FR-6, FR-7, FR-8.
"""

import logging
import sys
from pathlib import Path

import click
import pandas as pd

from workorder_clean import __version__
from workorder_clean.categorizer import categorize_description
from workorder_clean.cleaner import normalize_address, normalize_date, normalize_status
from workorder_clean.models import ColumnMapping, ValidationResult
from workorder_clean.reader import read_csv
from workorder_clean.reporter import format_report, generate_summary
from workorder_clean.validator import format_validation_report, validate_data_quality
from workorder_clean.writer import get_default_output_path, write_csv

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool, quiet: bool, log_level: str | None, log_file: str | None) -> None:
    """Configure logging based on CLI options."""
    if quiet:
        level = logging.ERROR
    elif verbose:
        level = logging.DEBUG
    elif log_level:
        level = getattr(logging, log_level.upper(), logging.INFO)
    else:
        level = logging.INFO

    handlers: list[logging.Handler] = []

    if log_file:
        handlers.append(logging.FileHandler(log_file))
    else:
        handlers.append(logging.StreamHandler(sys.stderr))

    logging.basicConfig(
        level=level,
        format="%(levelname)s: %(message)s",
        handlers=handlers,
    )


# Common options for column mapping (FR-9)
def column_options(func):
    """Add column mapping options to a command."""
    func = click.option(
        "--date-col",
        default="date",
        help="Date column name [default: date]",
    )(func)
    func = click.option(
        "--address-col",
        default="address",
        help="Address column name [default: address]",
    )(func)
    func = click.option(
        "--status-col",
        default="status",
        help="Status column name [default: status]",
    )(func)
    func = click.option(
        "--description-col",
        default="description",
        help="Description column name [default: description]",
    )(func)
    return func


@click.group()
@click.version_option(version=__version__, prog_name="workorder-clean")
@click.option("-q", "--quiet", is_flag=True, help="Suppress non-error output")
@click.option("-v", "--verbose", is_flag=True, help="Show detailed output")
@click.option(
    "--log-level",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"], case_sensitive=False),
    help="Set log level",
)
@click.option("--log-file", type=click.Path(), help="Write logs to file")
@click.pass_context
def main(ctx, quiet: bool, verbose: bool, log_level: str | None, log_file: str | None) -> None:
    """Clean and normalize property work order CSV files."""
    ctx.ensure_object(dict)
    ctx.obj["quiet"] = quiet
    ctx.obj["verbose"] = verbose
    setup_logging(verbose, quiet, log_level, log_file)


@main.command()
@click.argument("input_csv", type=click.Path(exists=False))
@click.option("-o", "--output", type=click.Path(), help="Output file path")
@click.option("--force", is_flag=True, help="Overwrite output file if exists")
@column_options
@click.pass_context
def clean(
    ctx,
    input_csv: str,
    output: str | None,
    force: bool,
    date_col: str,
    address_col: str,
    status_col: str,
    description_col: str,
) -> None:
    """Clean and normalize a work order CSV file.

    Normalizes dates to ISO 8601, standardizes addresses and statuses,
    and categorizes work orders by type.
    """
    input_path = Path(input_csv)
    column_mapping = ColumnMapping(
        date_col=date_col,
        address_col=address_col,
        status_col=status_col,
        description_col=description_col,
    )

    # Read and validate CSV
    df, result = read_csv(input_path, column_mapping)

    if not result.is_valid:
        for err in result.errors:
            click.echo(err.format(), err=True)
        raise SystemExit(1)

    if df is None or len(df) == 0:
        # Empty CSV - just write headers with category
        if df is not None:
            df["category"] = pd.Series(dtype=str)
        else:
            df = pd.DataFrame(columns=list(column_mapping.required_columns()) + ["category"])

    else:
        # Apply normalizations
        df[date_col] = df[date_col].apply(normalize_date)
        df[address_col] = df[address_col].apply(normalize_address)
        df[status_col] = df[status_col].apply(normalize_status)

        # Add category column (AC-6.1: appended as last column)
        df["category"] = df[description_col].apply(categorize_description)

    # Determine output path (AC-6.3)
    if output:
        output_path = Path(output)
    else:
        output_path = get_default_output_path(input_path)

    # Write output
    if not write_csv(df, output_path, force):
        raise SystemExit(1)


@main.command()
@click.argument("input_csv", type=click.Path(exists=False))
@click.option("-o", "--output", type=click.Path(), help="Write report to file")
@click.option(
    "--format",
    "fmt",
    type=click.Choice(["text", "json", "csv"], case_sensitive=False),
    default="text",
    help="Output format [default: text]",
)
@column_options
@click.pass_context
def summary(
    ctx,
    input_csv: str,
    output: str | None,
    fmt: str,
    date_col: str,
    address_col: str,
    status_col: str,
    description_col: str,
) -> None:
    """Generate a summary report from a work order CSV.

    Shows counts by status and category, plus data quality metrics.
    """
    input_path = Path(input_csv)
    column_mapping = ColumnMapping(
        date_col=date_col,
        address_col=address_col,
        status_col=status_col,
        description_col=description_col,
    )

    # Read and validate CSV
    df, result = read_csv(input_path, column_mapping)

    if not result.is_valid:
        for err in result.errors:
            click.echo(err.format(), err=True)
        raise SystemExit(1)

    if df is None:
        df = pd.DataFrame()

    # Apply normalizations to get accurate counts
    if len(df) > 0:
        df[date_col] = df[date_col].apply(normalize_date)
        df[status_col] = df[status_col].apply(normalize_status)
        df["category"] = df[description_col].apply(categorize_description)

    # Generate report
    report = generate_summary(df, status_col=status_col, category_col="category", date_col=date_col)
    report_text = format_report(report, fmt)

    # Output (AC-7.5, AC-7.6)
    if output:
        Path(output).write_text(report_text + "\n", encoding="utf-8")
        if not ctx.obj.get("quiet"):
            click.echo(f"Report written to {output}", err=True)
    else:
        click.echo(report_text)


@main.command()
@click.argument("input_csv", type=click.Path(exists=False))
@click.option("--strict", is_flag=True, help="Treat warnings as errors")
@column_options
@click.pass_context
def validate(
    ctx,
    input_csv: str,
    strict: bool,
    date_col: str,
    address_col: str,
    status_col: str,
    description_col: str,
) -> None:
    """Validate CSV structure and data quality.

    Checks for required columns, empty fields, and unparseable dates.
    """
    input_path = Path(input_csv)
    column_mapping = ColumnMapping(
        date_col=date_col,
        address_col=address_col,
        status_col=status_col,
        description_col=description_col,
    )

    # Read CSV
    df, result = read_csv(input_path, column_mapping)

    # If we got a DataFrame, do data quality validation
    if df is not None:
        validate_data_quality(df, column_mapping, result)

    # Format and output report
    report = format_validation_report(result, strict=strict)
    click.echo(report)

    # Exit codes (AC-8.5, AC-8.6, AC-8.7)
    if not result.is_valid:
        raise SystemExit(1)
    if strict and result.has_warnings():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
