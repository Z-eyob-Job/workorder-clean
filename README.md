# workorder-clean

CLI tool that cleans and normalizes messy property work order CSVs.

## Installation

```bash
git clone <repo-url>
cd workorder-clean
pip install -e .
```

For development (includes pytest):
```bash
pip install -e ".[dev]"
```

## Quick Start

```bash
# Clean a CSV (normalizes dates, addresses, statuses; adds category column)
workorder-clean clean examples/sample_input.csv -o cleaned.csv

# Generate a summary report
workorder-clean summary examples/sample_input.csv

# Validate CSV structure and data quality
workorder-clean validate examples/sample_input.csv
```

## Command Reference

| Command | Purpose |
|---------|---------|
| `clean INPUT.csv -o OUTPUT.csv` | Normalize dates/addresses/statuses, add category |
| `summary INPUT.csv [--format json]` | Count by status and category |
| `validate INPUT.csv [--strict]` | Check structure and data quality |

All commands support `--date-col`, `--address-col`, `--status-col`, `--description-col` for custom column names.

```bash
workorder-clean --help           # Global options
workorder-clean <command> --help # Command-specific options
```

## Running Tests

```bash
pytest tests/ -v
```

With coverage:
```bash
pytest tests/ --cov=src/workorder_clean
```

## Project Structure

```
workorder-clean/
├── src/workorder_clean/
│   ├── __init__.py      # Package version
│   ├── cli.py           # Click commands
│   ├── models.py        # ValidationResult, enums
│   ├── reader.py        # CSV parsing and validation
│   ├── cleaner.py       # Date/address/status normalization
│   ├── categorizer.py   # Work order categorization
│   └── reporter.py      # Summary report generation
├── tests/
│   ├── fixtures/        # Test CSV files
│   ├── test_models.py
│   ├── test_reader.py
│   ├── test_cleaner.py
│   └── test_cli.py
├── examples/
│   └── sample_input.csv # 15-row sample for testing
├── transcripts/         # Agentic workflow logs
├── pyproject.toml
├── CLAUDE.md            # AI coding guidelines
├── SPEC.md              # Requirements specification
└── README.md
```

## Documentation

- **[SPEC.md](SPEC.md)** - Full requirements specification with acceptance criteria
- **[transcripts/](transcripts/)** - Agentic workflow log (spec review, plan, tasks)
